import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from opentelemetry.context import Context, attach, detach
from opentelemetry.instrumentation.langchain import LangchainInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter


@pytest.fixture
def exporter():
    return InMemorySpanExporter()


@pytest.fixture
def provider(exporter):
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    return provider


@pytest.fixture
def instrumentor():
    instrumentor = LangchainInstrumentor()
    # The instrumentor leaves its ended chat span current, which later tests would read.
    token = attach(Context())
    yield instrumentor
    instrumentor.uninstrument()
    detach(token)


def test_chat_model_call_emits_a_chat_span(exporter, provider, instrumentor):
    instrumentor.instrument(tracer_provider=provider)

    FakeListChatModel(responses=["hi"]).invoke("hello")

    assert [span.name for span in exporter.get_finished_spans()] == ["FakeListChatModel.chat"]
