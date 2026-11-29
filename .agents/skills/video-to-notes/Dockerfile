FROM python:3.11-slim
ENV HF_HOME=/cache
RUN pip install --no-cache-dir faster-whisper==1.2.1 numpy && python -c "from faster_whisper.utils import download_model; download_model('small')" && chmod -R a+rX /cache
