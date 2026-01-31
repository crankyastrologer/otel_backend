# test_client.py
import time
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource

# 1. Configure the Exporter to point to YOUR Gateway (not Tempo directly)
# Note: We append /v1/traces because that's what the OTel exporter expects
gateway_url = "http://localhost:8000/v1/traces"

# 2. Define the Resource (Service Name)
resource = Resource(attributes={
    "service.name": "payment-service",  # This will show up in Grafana
    "deployment.environment": "production"
})

# 3. Initialize the Tracer
provider = TracerProvider(resource=resource)
trace.set_tracer_provider(provider)

# 4. Setup the Exporter with your API Key
exporter = OTLPSpanExporter(
    endpoint=gateway_url,
    headers={
        "x-api-key": "sk_test_12345"  # The key we created in init_db.py
    }
)

# 5. Add the processor to the provider
provider.add_span_processor(BatchSpanProcessor(exporter))
tracer = trace.get_tracer(__name__)

# --- GENERATE TRACES ---
print(f"📡 Sending traces to {gateway_url}...")

with tracer.start_as_current_span("process_payment") as parent_span:
    parent_span.set_attribute("user.id", "u_999")
    parent_span.set_attribute("amount", 100.50)

    # Simulate work
    time.sleep(0.1)

    # Create a child span (nested)
    with tracer.start_as_current_span("validate_card") as child_span:
        child_span.set_attribute("card.type", "visa")
        time.sleep(0.2)
        print("   ✅ Generated span: validate_card")

    print("   ✅ Generated span: process_payment")

# Force flush to ensure it sends immediately
provider.force_flush()
print("🚀 Done! Check your Gateway logs.")