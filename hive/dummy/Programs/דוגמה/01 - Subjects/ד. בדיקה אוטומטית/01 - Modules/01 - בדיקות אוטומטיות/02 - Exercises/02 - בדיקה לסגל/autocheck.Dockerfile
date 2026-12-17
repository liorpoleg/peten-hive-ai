FROM python:3.13-slim-bullseye
WORKDIR /
RUN mkdir -p /mnt/autocheck
COPY autocheck.py autocheck.py 
CMD ["python", "autocheck.py"]