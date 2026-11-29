# Local benchmark context is assembled by run.py, never the repository root.
FROM public.ecr.aws/lambda/python:3.12
COPY requirements.txt ${LAMBDA_TASK_ROOT}/requirements.txt
RUN pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt
COPY code/ ${LAMBDA_TASK_ROOT}/
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["bench_server.handler"]
