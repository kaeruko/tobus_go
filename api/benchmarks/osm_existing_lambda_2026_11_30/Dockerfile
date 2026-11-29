ARG BASE_IMAGE=314267685786.dkr.ecr.us-west-2.amazonaws.com/toeigo-api@sha256:ad4b8353231439eaaee7cdb2eb3f87eb97ad0825f153511b3eb898a0cfc1bb29
FROM ${BASE_IMAGE}
# No pip install: retain the deployed runtime and every dependency exactly.
COPY code/ ${LAMBDA_TASK_ROOT}/
COPY osm/ /opt/osm-display/
ENV OSM_DISPLAY_NETWORK_PATH=/opt/osm-display/network.json.gz
ENV OSM_DISPLAY_NETWORK_SHA256=747819f74d8742201fb3b3e34ed6f53b5deac547b98baaf618e47d647ba3780d
CMD ["server.handler"]
