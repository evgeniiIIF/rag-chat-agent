# core/rag

Документ → чанки → эмбеддинги → векторное хранилище в памяти.

## Логика (граф)

```text
`RagIndexer.index(path)` — главный вход
 ├─ `_chunked(path)` в спане `rag.chunking`
 │   ├─ `DocumentLoader.load()` — Docling, `HierarchicalChunker`: абзац = чанк, список = один чанк
 │   ├─ `ChunkMerger.merge()` — короткие заголовки/подводки приклеиваются к следующему чанку; `RAG_DROP_TITLE` выбрасывает заголовок документа
 │   └─ `ChunkDumper.dump()` — чанки в `.artifacts/chunks.md` для чтения глазами
 └─ `_embedded(chunks)` в спане `rag.embedding`
     └─ `InMemoryVectorStore.from_documents(chunks, EmbeddingsFactory.create())`
```

Ошибки: падение Docling не глотается — приложение не стартует без индекса (лучше явный отказ, чем пустые ответы).

Почему готовые: нарезка и эмбеддинги — пакеты (`docling`, `langchain_docling`), своего кода только склейка заголовков — правило уникальной бизнес-логики.

## Файлы

- `document_loader.py` — `DocumentLoader.load`: файл → чанки по структуре.
- `chunk_merger.py` — `ChunkMerger.merge`: заголовок без точки на конце и короче 100 символов приклеивается к содержимому.
- `chunk_dumper.py` — `ChunkDumper.dump`: markdown с номерами и длинами.
- `embeddings_factory.py` — `EmbeddingsFactory.create`: тот же провайдер и ключ, что у чат-модели.
- `rag_indexer.py` — `RagIndexer.index`: оркестратор, два спана в трассе.
