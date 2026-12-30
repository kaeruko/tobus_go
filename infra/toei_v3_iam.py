"""Render least-privilege inline policies. No AWS API calls or credentials.

Run python infra/toei_v3_iam.py --help from the repository root.
The approval authority, stage builder and deployment role remain separate.
"""
import argparse
import json
import re
from pathlib import Path

ARTIFACTS = ("gtfs/toei/versions/*.zip", "gtfs/toei/compiled/v3/*/*.pkl.gz",
             "gtfs/toei/native/legacy_alias_reference/*.json",
             "gtfs/toei/native/editorial_bindings/*.json",
             "gtfs/toei/native/explore_snapshot/*.json",
             "deployments/prebuilt/*/app_data.pkl")
PUBLIC = "gtfs/toei/production/"
MANIFEST = PUBLIC + "manifests/*.json"
REVIEWS = (PUBLIC + "approvals/*.json", PUBLIC + "evidence/*.json")
STATE = "gtfs/toei/state.json"
WEEKLY = PUBLIC + "weekly/*.json"
TRUST = {"Version": "2012-10-17", "Statement": [
    {"Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"}, "Action": "sts:AssumeRole"}]}


def policy(account, source, destination, api, publisher, *, direct_probe=False,
           builder=None, reviewer=None, coordinator=None, alert_topic=None):
    if not re.fullmatch(r"[0-9]{12}", account):
        raise ValueError("invalid account")
    if source == destination or api == publisher:
        raise ValueError("separate resources required")
    for name in (source, destination):
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", name):
            raise ValueError("invalid bucket")
    for name in (api, publisher):
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", name):
            raise ValueError("invalid function")
    if direct_probe and not all(name.startswith("toeigo-v3check-")
                                for name in (source, destination, api, publisher)):
        raise ValueError("direct invoke is restricted to isolated test resources")
    suffix = "us-west-2:" + account
    target = "arn:aws:lambda:" + suffix + ":function:" + api
    src, dst = ["arn:aws:s3:::" + name for name in (source, destination)]

    def allow(actions, resources, **conditions):
        rule = {"Effect": "Allow", "Action": actions, "Resource": resources}
        if conditions:
            rule["Condition"] = conditions
        return rule

    def keys(bucket, patterns):
        return [bucket + "/" + key for key in patterns]

    def document(name, statements):
        log = "arn:aws:logs:" + suffix + ":log-group:/aws/lambda/" + name + ":*"
        return {"Version": "2012-10-17", "Statement": [
            allow(["logs:CreateLogStream", "logs:PutLogEvents"], log),
            *statements,
            {"Effect": "Deny", "Action": ["s3:PutObject", "s3:DeleteObject", "s3:DeleteObjectVersion"],
             "Resource": keys(dst, REVIEWS)}]}

    read = (*ARTIFACTS, MANIFEST, *REVIEWS, WEEKLY)
    immutable = (*ARTIFACTS, MANIFEST)
    actions = ["lambda:GetFunctionConfiguration", "lambda:UpdateFunctionConfiguration"]
    if direct_probe:
        actions.append("lambda:InvokeFunction")
    roles = {"api": document(api, [allow("s3:GetObject", keys(dst, read))]),
            "publisher": document(publisher, [
                allow("s3:GetObject", keys(src, (*ARTIFACTS, "gtfs/toei/staging/manifests/*.json"))),
                allow("s3:GetObject", keys(dst, (*read, STATE, "gtfs/toei/manifests/*.json"))),
                allow("s3:ListBucket", dst, StringLike={"s3:prefix": list(immutable)}),
                allow("s3:PutObject", keys(dst, immutable), StringEquals={"s3:if-none-match": "*"}),
                allow("s3:PutObject", dst + "/" + STATE, Null={"s3:if-match": "false"},
                      StringNotEquals={"s3:if-match": "*"}),
                allow(actions, target)])}
    if all(x is None for x in (builder, reviewer, coordinator, alert_topic)):
        return roles
    functions = (builder, reviewer, coordinator, api, publisher)
    if len(set(functions)) != 5 or not all(re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", f or "")
                                           for f in functions):
        raise ValueError("distinct weekly functions required")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,256}", alert_topic or ""):
        raise ValueError("explicit alert topic required")
    if direct_probe and not all(n.startswith("toeigo-v3check-") for n in (*functions, alert_topic)):
        raise ValueError("isolated weekly rehearsal required")
    stage = (*ARTIFACTS, "gtfs/toei/staging/manifests/*.json")
    roles["builder"] = document(builder, [
        allow("s3:GetObject", keys(src, stage)),
        allow("s3:ListBucket", src, StringLike={"s3:prefix": list(stage)}),
        allow("s3:PutObject", keys(src, stage), StringEquals={"s3:if-none-match": "*"})])
    roles["reviewer"] = document(reviewer, [
        allow("s3:GetObject", keys(src, stage)),
        allow("s3:GetObject", keys(dst, (STATE, MANIFEST, *REVIEWS, WEEKLY))),
        allow("s3:ListBucket", dst, StringLike={"s3:prefix": WEEKLY}),
        allow("s3:PutObject", keys(dst, (WEEKLY,)), StringEquals={"s3:if-none-match": "*"})])
    roles["coordinator"] = document(coordinator, [
        allow("s3:GetObject", dst + "/" + STATE),
        allow("lambda:InvokeFunction", ["arn:aws:lambda:" + suffix + ":function:" + f
                                        for f in (builder, reviewer, publisher)]),
        allow("sns:Publish", "arn:aws:sns:" + suffix + ":" + alert_topic)])
    return roles


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("account", "source", "destination", "api", "publisher"):
        parser.add_argument("--" + arg, required=True)
    parser.add_argument("--direct-probe", action="store_true")
    for arg in ("builder", "reviewer", "coordinator", "alert-topic"):
        parser.add_argument("--" + arg)
    parser.add_argument("--output", required=True, type=Path)
    args = vars(parser.parse_args())
    out = args.pop("output")
    policies = policy(**args)
    out.mkdir(parents=True, exist_ok=False)
    for key, data in dict(policies, trust=TRUST).items():
        (out / (key + ".json")).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
