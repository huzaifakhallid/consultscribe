#!/bin/sh
# Start HAPI in the background, wait for it, seed the demo patients, then serve the app.
# GROQ_API_KEY, DEMO_PASSWORD and SESSION_SECRET come from the Space's secrets.
set -e

cd /home/user/app/hapi
java -Xmx1g \
  -Dserver.address=127.0.0.1 \
  -Dhapi.fhir.fhir_version=R4 \
  -Dspring.datasource.url=jdbc:h2:mem:hapi \
  --class-path main.war \
  -Dloader.path=main.war!/WEB-INF/classes/,main.war!/WEB-INF/ \
  org.springframework.boot.loader.PropertiesLauncher &

echo "waiting for HAPI FHIR..."
until curl -sf http://127.0.0.1:8080/fhir/metadata > /dev/null; do sleep 3; done

cd /home/user/app/backend
uv run --no-sync python -m app.seed
exec uv run --no-sync uvicorn app.main:app --host 0.0.0.0 --port 7860 \
  --proxy-headers --forwarded-allow-ips '*'
