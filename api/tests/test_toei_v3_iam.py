"""Offline checks for the rendered role boundaries used by the AWS rehearsal."""
from fnmatch import fnmatchcase
import importlib.util
from pathlib import Path
import unittest

from toei_gtfs_release_manifest import ARTIFACTS, artifact_key

spec = importlib.util.spec_from_file_location(
    "toei_v3_iam", Path(__file__).resolve().parents[2] / "infra" / "toei_v3_iam.py")
iam = importlib.util.module_from_spec(spec)
spec.loader.exec_module(iam)


def matches(policy, action, resource):
    def values(arg):
        return [arg] if isinstance(arg, str) else arg
    return [s for s in policy["Statement"] if s["Effect"] == "Allow"
            and action in values(s["Action"])
            and any(fnmatchcase(resource, x) for x in values(s["Resource"]))]


class TestV3Iam(unittest.TestCase):
    def setUp(self):
        self.args = dict(account="000000000000", source="toeigo-v3check-src", destination="toeigo-v3check-dst",
                         api="toeigo-v3check-api", publisher="toeigo-v3check-publish")
        self.policies = iam.policy(**self.args)
        self.api = self.policies["api"]
        self.pub = self.policies["publisher"]
        self.src = "arn:aws:s3:::" + self.args["source"] + "/"
        self.dst = "arn:aws:s3:::" + self.args["destination"] + "/"
        self.target = "arn:aws:lambda:us-west-2:000000000000:function:" + self.args["api"]

    def test_artifact_shapes_and_preconditions(self):
        for name in ARTIFACTS:
            key = artifact_key(name, "1" * 64, "2" * 64)
            with self.subTest(name=name):
                self.assertTrue(matches(self.api, "s3:GetObject", self.dst + key))
                self.assertTrue(matches(self.pub, "s3:GetObject", self.src + key))
                self.assertFalse(matches(self.api, "s3:GetObject", self.src + key))
                rule, = matches(self.pub, "s3:PutObject", self.dst + key)
                self.assertEqual(rule["Condition"]["StringEquals"]["s3:if-none-match"], "*")
                self.assertFalse(matches(self.pub, "s3:PutObject", self.src + key))
        rule, = matches(self.pub, "s3:PutObject", self.dst + iam.STATE)
        self.assertEqual(rule["Condition"]["Null"]["s3:if-match"], "false")
        self.assertEqual(rule["Condition"]["StringNotEquals"]["s3:if-match"], "*")

    def test_execution_roles_cannot_approve_or_delete(self):
        for policy in self.policies.values():
            for pattern in iam.REVIEWS:
                key = self.dst + pattern.replace("*", "a" * 64)
                self.assertTrue(matches(policy, "s3:GetObject", key))
                self.assertFalse(matches(policy, "s3:PutObject", key))
            for s in policy["Statement"]:
                if s["Effect"] == "Allow":
                    self.assertNotIn("Delete", str(s["Action"]))
                    self.assertNotIn("iam:", str(s["Action"]))
                    self.assertNotIn("*", str(s["Action"]))
                    self.assertNotEqual(s["Resource"], "*")
        self.assertFalse(any("s3:Put" in str(s["Action"]) for s in self.api["Statement"]
                             if s["Effect"] == "Allow"))

    def test_only_publisher_can_update_exact_api(self):
        op = "lambda:UpdateFunctionConfiguration"
        self.assertTrue(matches(self.pub, op, self.target))
        self.assertFalse(matches(self.api, op, self.target))
        self.assertFalse(matches(self.pub, op, self.target + "-other"))
        self.assertFalse(matches(self.pub, "lambda:UpdateFunctionCode", self.target))
        self.assertFalse(matches(self.pub, "lambda:InvokeFunction", self.target))
        rehearsal = iam.policy(**self.args, direct_probe=True)
        self.assertTrue(matches(rehearsal["publisher"], "lambda:InvokeFunction", self.target))
        with self.assertRaises(ValueError):
            iam.policy(**dict(self.args, api="toeigo-api"), direct_probe=True)

    def test_reject_ambiguous_or_unscoped_targets(self):
        for change in (dict(destination=self.args["source"]), dict(api=self.args["publisher"]),
                       dict(source="*"), dict(account="*:123"), dict(api="other:*")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                iam.policy(**dict(self.args, **change))

    def test_weekly_role_boundaries(self):
        functions = dict(builder="builder", reviewer="reviewer", coordinator="weekly", alert_topic="alert")
        roles = iam.policy(**self.args, **functions)
        for role, doc in roles.items():
            for key, writer in [(iam.STATE, "publisher"), (iam.WEEKLY, "reviewer"),
                                (iam.MANIFEST, "publisher"), (iam.REVIEWS[0], None), (iam.REVIEWS[1], None)]:
                rules = matches(doc, "s3:PutObject", self.dst + key.replace("*", "a" * 64))
                self.assertEqual(bool(rules), role == writer)
                if writer == role and key == iam.WEEKLY:
                    self.assertEqual(rules[0]["Condition"]["StringEquals"]["s3:if-none-match"], "*")
            self.assertEqual(bool(matches(doc, "lambda:UpdateFunctionConfiguration", self.target)),
                             role == "publisher")
            self.assertFalse(matches(doc, "lambda:InvokeFunction", self.target))
            self.assertEqual(bool(matches(doc, "sns:Publish", "arn:aws:sns:us-west-2:000000000000:alert")),
                             role == "coordinator")
        for change in (dict(builder="reviewer"), dict(alert_topic="*"), dict(coordinator=None)):
            with self.assertRaises(ValueError):
                iam.policy(**self.args, **dict(functions, **change))
