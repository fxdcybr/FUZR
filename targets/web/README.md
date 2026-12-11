# OWASP BWA target notes

FUZR HTTP mode sends a controlled number of GET requests to one selected query parameter. It can preserve other required query parameters using repeated `--fixed-param KEY=VALUE` arguments.

Before testing:
1. Use only your own intentionally vulnerable lab VM.
2. Keep the vulnerable VM on an isolated virtual network.
3. Identify the exact application URL and parameter manually.
4. Confirm the selected request uses GET.
5. Start with a small count and a delay between requests.
6. Review the report; HTTP 5xx responses and timeouts are anomalies, not confirmed vulnerabilities.

Example:
```bash
python -m fuzr.cli http \
  --url "http://BWA-IP/mutillidae/index.php?page=user-info.php" \
  --param username \
  --fixed-param "password=test" \
  --fixed-param "user-info-php-submit-button=View Account Details" \
  --count 10 \
  --delay 0.5
```

Replace `BWA-IP` with the address of your own lab VM. Use dummy credentials only.

Current HTTP mode:
- GET requests only.
- One selected query parameter fuzzed per run.
- Existing URL query parameters are retained.
- Additional fixed query parameters are supported.
- No crawling, POST bodies, authentication/session management, or destructive actions.
