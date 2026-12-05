# OWASP BWA target notes

FUZR's HTTP mode is deliberately narrow: it sends a small number of GET requests to **one endpoint and one parameter** that you select.

Before testing:
1. Keep OWASP BWA isolated on a host-only/internal virtual network.
2. Identify the exact application URL and parameter manually.
3. Verify the endpoint is intended for testing and does not perform destructive actions.
4. Begin with `--iterations 10 --delay 1.0`.
5. Review the JSON report; HTTP 500/timeouts are anomalies requiring manual investigation, not confirmed vulnerabilities.

Example command (replace placeholders with your lab's actual values):
```bash
python -m fuzr.cli http --url "http://BWA-IP/your-lab-endpoint" --param "input" --iterations 10 --delay 1
```

Current HTTP mode:
- GET requests only.
- One parameter per run.
- No crawling, authentication handling, payload exploitation, or destructive requests.
