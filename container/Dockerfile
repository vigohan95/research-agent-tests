# Build from the repository root: docker build -f container/Dockerfile --target sandbox .
ARG PYTHON=python:3.12-slim

FROM ${PYTHON} AS fetch
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
ARG REPO=https://github.com/mne-tools/mne-python.git
ARG BUGGY=b46a31b407a35c4cd2c56a92988f7cf59405bedc
ARG FIXED=924975212e939ab2d88cd6e43ddea391103e80c9
RUN git init -q /src && git -C /src remote add origin "$REPO" \
    && git -C /src fetch -q --depth 1 origin "$FIXED" "$BUGGY" \
    && mkdir /buggy /fixed \
    && git -C /src archive "$BUGGY" | tar -x -C /buggy \
    && git -C /src archive "$FIXED" | tar -x -C /fixed

# What an agent would get: the buggy commit as plain files, no .git, no git binary.
FROM ${PYTHON} AS sandbox
COPY rerun/requirements-main.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --only-binary :all: -r /tmp/requirements.txt
COPY --from=fetch /buggy /work/repo
COPY container/probe.py /probe.py
RUN useradd -m agent && chown -R agent /work
USER agent
WORKDIR /work/repo
CMD ["python", "/probe.py"]

# The grader adds the fixed tree and the saved agent output. It never runs in the sandbox image.
FROM sandbox AS grader
USER root
RUN apt-get update && apt-get install -y --no-install-recommends patch \
    && rm -rf /var/lib/apt/lists/*
COPY --from=fetch /fixed /ref/fixed
COPY pilot/cases.json pilot/results3.jsonl /ref/pilot/
COPY pilot/tests3 /ref/pilot/tests3
COPY pilot/fixes3 /ref/pilot/fixes3
COPY container/grade.py /grade.py
USER agent
WORKDIR /tmp
ENTRYPOINT ["python", "/grade.py"]
CMD ["mne-14439"]
