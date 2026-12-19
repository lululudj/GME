FROM python:3.12-alpine
LABEL org.opencontainers.image.title="GME research tools" \
      org.opencontainers.image.description="Recompute out-of-core MoE benchmarks and convert single IQ4_NL rows on CPU" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.source="https://github.com/lululudj/GME"
WORKDIR /opt/gme
COPY gme.py VERSION LICENSE THIRD_PARTY.md ./
COPY src/embedding.py src/
COPY benchmarks/embedding.py benchmarks/embedding.json benchmarks/helix_pilot.py benchmarks/
USER 65532:65532
ENTRYPOINT ["python", "-B", "/opt/gme/gme.py"]
CMD ["all"]
