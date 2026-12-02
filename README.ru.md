# infra-fixtures

Переиспользуемые фикстуры и хелперы pytest для интеграционных тестов
инфраструктуры.

Репозиторий — небольшой набор инструментов: универсальная тестовая
инфраструктура лежит в `src/` и импортируется готовыми примерами тестов из
`examples/`. Основной фокус — интеграционное тестирование в
[minikube](https://minikube.sigs.k8s.io/) (включая проверку установки
[metacontroller](https://metacontroller.github.io/metacontroller/)), плюс
отдельные хелперы для GitLab CI, Kubernetes и хостов под
Ansible/testinfra.

**Документация:** [README.md](README.md) — английская версия этого документа.

## Структура проекта

```
infra-fixtures/
├── src/                                # переиспользуемые фикстуры и хелперы
│   ├── minikube.py                     # lifecycle minikube, обёртки kubectl, port-forward
│   ├── k8s.py                          # класс PortForward (API python-kubernetes)
│   ├── gitlab.py                       # фикстуры и модели для линтинга GitLab CI пайплайнов
│   ├── os.py                           # утилиты хоста: ping, env vars, рабочая директория
│   └── infratest.py                    # фикстуры testinfra/Ansible
├── examples/                           # готовые примеры тестов
│   ├── test_integration_minikube.py    # тесты установки базового пакета metacontroller в minikube
│   ├── test_consul.py                  # проверки кластера Consul (testinfra)
│   ├── test_gitlab.py                  # пример линтинга GitLab CI пайплайна
│   └── test_postgres_in_k8s.py         # подключение к PostgreSQL через port-forward
└── tests/                              # тесты самой библиотеки
    └── test_os.py                      # юнит-тесты для src/os.py
```

## Требования

- Python 3.10+
- [pytest](https://docs.pytest.org/)
- Зависимости отдельных примеров — устанавливаются только если вы их запускаете:

| Пример / модуль             | Дополнительные зависимости                            |
|-----------------------------|-------------------------------------------------------|
| `test_integration_minikube` | бинарники `docker`, `kubectl`, `minikube`             |
| `test_consul`               | `pytest-testinfra`, `requests`, `ansible`            |
| `test_gitlab`               | `python-gitlab`, `PyYAML`                            |
| `test_postgres_in_k8s`      | `kubernetes`, `psycopg2-binary`                      |

Отдельной упаковки нет: запускайте pytest из корня репозитория — пакет `src`
будет доступен для импорта как `src.*`.

## Быстрый старт

```bash
cd infra-fixtures

# Тесты установки базового пакета metacontroller (поднимает отдельный minikube-профиль)
pytest examples/test_integration_minikube.py -s

# Юнит-тесты самой библиотеки
pytest tests/
```

Пример с minikube:

1. поднимает изолированный minikube-профиль (по умолчанию `metacontroller-it`);
2. устанавливает metacontroller из официального kustomize-каталога production
   (или из helm-чарта, см. ниже);
3. проверяет работоспособность установки и затем удаляет профиль.

### Что проверяется

- под metacontroller в состоянии `Running` и StatefulSet готов;
- CRD `compositecontrollers` и `controllerrevisions` зарегистрированы
  и находятся в состоянии `Established`;
- API-группа `metacontroller.k8s.io/v1` отвечает, оба ресурса доступны
  для листинга;
- StatefulSet использует официальный образ metacontroller;
- ServiceAccount `metacontroller` создан.

## Модуль `src/minikube`

Фикстуры и хелперы для тестов на эфемерном кластере minikube.

### Фикстуры

| Фикстура         | Scope   | Назначение                                                        |
|------------------|---------|-------------------------------------------------------------------|
| `cluster`        | module  | Запускает/удаляет minikube-профиль                                |
| `kubectl_context`| module  | Проверяет, что kubectl указывает на профиль                       |

Хелперы: `run()`, `minikube()`, `kubectl()`, `wait_pod_ready()`
и контекст-менеджер `port_forward()` (пробрасывает ClusterIP-сервис на
свободный локальный порт, с опциональной проверкой готовности сервиса):

```python
from src.minikube import port_forward

with port_forward("dev-mdb-mq", "webhook-service", probe=my_probe) as url:
    requests.post(f"{url}/finalize", json=payload)
```

### Переменные окружения

| Переменная              | По умолчанию                 | Назначение                                        |
|-------------------------|------------------------------|---------------------------------------------------|
| `MINIKUBE_PROFILE`      | `metacontroller-it`          | Имя minikube-профиля                              |
| `MINIKUBE_DRIVER`       | `docker`                     | Драйвер minikube                                  |
| `KEEP_CLUSTER`          | не задана                    | `1` — не удалять профиль после тестов             |
| `SKIP_MINIKUBE_START`   | не задана                    | `1` — профиль уже запущен                         |
| `METACONTROLLER_CHART`  | не задана                    | helm-чарт для установки metacontroller            |
| `METACONTROLLER_KUSTOMIZE` | официальный каталог production | kustomize-источник для metacontroller          |

> Helm-чарт metacontroller на GitHub Pages больше недоступен (404), поэтому
> по умолчанию установка идёт из официального kustomize-каталога.

## Остальные модули

- **`src/k8s`** — класс `PortForward` поверх streaming API клиента
  `kubernetes`; используется в `examples/test_postgres_in_k8s.py` для прямого
  доступа к поду PostgreSQL.
- **`src/gitlab`** — фикстура `gitlab_ci_pipeline` и модели `Pipeline`/`Job`,
  линтящие CI YAML через API GitLab; см. `examples/test_gitlab.py`.
- **`src/os`** — хелпер `ping_host()` и фикстуры `set_environ`, `change_dir`.
- **`src/infratest`** — фикстуры `AnsibleVars` / `default_ansible_vars` для
  наборов на testinfra; см. `examples/test_consul.py`.

## Маркеры pytest

Зарегистрированы в `tests/conftest.py`:

- `network` — тесты, которым нужен интернет (запуск с `-m network`);
- `slow` — медленные тесты (исключить: `-m "not slow"`).

## Лицензия

[MIT](LICENSE)
