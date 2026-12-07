# core/observability

## Логика

1. Что делает — по флагам из `.env` выбирает, куда отправлять трассы: в Phoenix, в Langfuse, в оба или никуда. Отдельно настраивает логи, чтобы в каждой строке был `trace_id`.

   Флаги читаются при старте приложения, а не при сборке Docker-образа: `TRACING_ENABLED` — общий выключатель, `PHOENIX_ENABLE` и `LANGFUSE_ENABLE` — выбор бэкендов. Те же флаги `docker-compose.yml` использует в `include`, чтобы поднять или не поднять контейнеры Phoenix и Langfuse.

2. Entry point — `tracer_factory.py:TracerFactory.create(settings)`. Логи стартуют из `log_configurator.py:LogConfigurator.configure(level)`.

3. Вход → Выход:
   - вход: `Settings` с флагами и ключами, а на каждый запрос — `TraceContext` и атрибуты спана;
   - выход: готовый `Tracer`, callbacks для LangChain, отправленные спаны и настроенный logging.

4. Цепочка вызовов:
   1. `TracerFactory.create(settings)` — читает флаги из `.env` через `Settings`. Если `TRACING_ENABLED=false`, возвращает `NoopTracer`. Если включён один бэкенд, возвращает его. Если оба, собирает `CompositeTracer`. Импорт Phoenix и Langfuse ленивый: без флага их пакеты не нужны. В compose те же `PHOENIX_ENABLE` и `LANGFUSE_ENABLE` выбирают `backend/infra/phoenix/true.yml` или `false.yml` и аналогично для Langfuse.
   2. `Tracer.enable()` — подключает выбранный бэкенд. Phoenix создаёт OTel-провайдер и включает `LangChainInstrumentor`. Langfuse настраивает клиент, проверяет доступность и при ошибке пишет warning, не роняя приложение. `CompositeTracer` вызывает `enable()` у каждого вложенного трассировщика.
   3. `Tracer.context(trace_marks)` — привязывает к текущему блоку `with` сессию, пользователя, теги и метаданные. Phoenix использует `using_attributes`, Langfuse — `propagate_attributes`. `CompositeTracer` входит во все контексты через `ExitStack` и выходит из них в обратном порядке.
   4. `Tracer.span(name, attributes)` — создаёт свой шаг внутри трассы. Без включённого бэкенда возвращает пустой контекст, поэтому вызов безопасен.
   5. `Tracer.annotate(attributes)` — дописывает атрибуты в текущий шаг. `CompositeTracer` передаёт их каждому бэкенду.
   6. `Tracer.callbacks()` — отдаёт обработчики для LangChain. Langfuse через `CallbackHandler` строит граф агента; остальные бэкенды возвращают пустой список.
   7. `Tracer.flush()` — досылает накопленные данные перед выходом. `CompositeTracer` вызывает `flush()` у каждого вложенного трассировщика.
   8. `LogConfigurator.configure(level)` — задаёт единый формат логов с `[trace=...]` и приглушает шумные библиотеки до WARNING.
   9. `TraceIdLogFilter.filter(record)` — добавляет в запись `trace_id` текущего OTel-спана; если OTel нет, пишет `-`.

5. Файлы:
   - `tracer.py` — общий интерфейс `Tracer`, от которого зависят остальные модули.
   - `tracer_factory.py` — выбирает бэкенд по флагам и собирает `CompositeTracer`.
   - `composite_tracer.py` — передаёт вызовы нескольким бэкендам сразу.
   - `noop_tracer.py` — заглушка, когда трассировка выключена.
   - `phoenix_tracer.py` — отправка трасс в Phoenix через OTel.
   - `langfuse_tracer.py` — отправка трасс в Langfuse и callbacks для графа агента.
   - `trace_context.py` — метки трассы: сессия, пользователь, теги, метаданные.
   - `log_configurator.py` — формат и уровень логов.
   - `trace_id_log_filter.py` — добавляет `trace_id` в каждую запись лога.
