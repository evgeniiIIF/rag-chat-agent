from langchain_core.embeddings import Embeddings
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from core.config import Settings
from core.llm.chat_model_factory import ChatModelFactory
from core.rag.embeddings_factory import EmbeddingsFactory

SETTINGS = Settings(
    OPENAI_API_KEY="ключ",
    OPENAI_BASE_URL="https://example.test/v1",
    OPENAI_MODEL="модель",
    LLM_TEMPERATURE=0.5,
    LLM_TIMEOUT_SECONDS=15.0,
    LLM_MAX_RETRIES=3,
    EMBEDDING_MODEL="эмбеддинги",
)


def test_chat_model_factory_passes_settings_to_model() -> None:
    model = ChatModelFactory.create(SETTINGS)

    assert isinstance(model, ChatOpenAI)
    assert model.openai_api_base == "https://example.test/v1"
    assert model.model_name == "модель"
    assert model.temperature == 0.5
    assert model.request_timeout == 15.0
    assert model.max_retries == 3


def test_chat_model_factory_leaves_temperature_to_provider_when_unset() -> None:
    model = ChatModelFactory.create(Settings(OPENAI_API_KEY="ключ", LLM_TEMPERATURE=None))

    assert isinstance(model, ChatOpenAI)
    assert model.temperature is None


def test_embeddings_factory_passes_settings_to_model() -> None:
    embeddings = EmbeddingsFactory.create(SETTINGS)

    assert isinstance(embeddings, OpenAIEmbeddings)
    assert isinstance(embeddings, Embeddings)
    assert embeddings.model == "эмбеддинги"
    assert embeddings.openai_api_base == "https://example.test/v1"
