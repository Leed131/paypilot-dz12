**Поточна реалізація — [revision2](revision2/README.md), за зауваженням Leed131.** Її B4 проходить, але повний daily 35/37 червоний. Нижче збережено докази першої реалізації як історію; вони не підміняють результат поточного head.

# B4: правка продуктового інструмента через гейт

Когорта й людські мітки залишаються тими самими: це перевірка застосованої правки, а не новий білд для підрахунку FHR. Оригінальний [B4/report.json](../../red_builds/B4/report.json) і [пропозиція healer](../../proposals/B4.md) не змінені.

## Два різні докази

1. **D22-on regression probe, без моделі:** [receipt.json](receipt.json). Старий повний продуктовий модуль дає 3 failed / 2 passed; виправлений — 5 passed. Реальні SQL-запити виконано над точним pinned seed у SQLite; адаптери задають лише DB/clock/defect/session runtime. D22 лишається ввімкненим. Незалежні рушії й seed перевірено SHA-256. Це локальна перевірка Python-коду, а не новий платний прогін Docker/агента.
2. **Той самий clean daily у CI:** [PR №6](https://github.com/Leed131/paypilot-dz12/pull/6), [run 46959192412](https://github.com/Leed131/paypilot-dz12/actions/runs/46959192412). Результат **success**: 45 offline, 37/37 daily, 149,9 с, $0,0152. [Сирий CI-звіт](ci-46959192412/report.json) і [download receipt](ci-46959192412/download-receipt.json) збережено. Daily не вмикає D22; каузальність виправлення показує перший доказ.

[Diff продуктового коду](product-change.patch) обчислює місячний залишок із неокруглених полів LimitStatus, з clamp 0 і кінцевим округленням. Раннє округлення витрат GBP 1.50 втратило б 1 цент. [Старий результат](base-D22-results.json) і [виправлений](fix-D22-results.json) містять точні числа.

## Відтворення без мережі та моделі

Потрібні Python 3.12, checkout цього репозиторію та окрема точна копія стенду `sergeytkachenko/paypilot-stand-shared@74f1995ca8e8e64e4526e374535c2c4e71a2bde1`. Візьміть baseline `agent-code/app/agent/tools.py` з preparation commit `27cafdb30adbde919479ec6c01ae607254528b13`, а виправлений файл і regression-тести — з repair commit `395d28d561434cf2ac51ddb012eb806020fe6d58`.

```bash
python3 evals/healer/code-fix/B4/run_b4_regression.py \
  --stand-source /path/to/pinned-stand \
  --baseline-agent-source /path/to/original-tools.py \
  --fixed-agent-source agent-code/app/agent/tools.py \
  --tests tests/test_b4_agent_limits.py \
  --out /path/to/new-probe-results
```

Сирі stdout/stderr і receipt збережені без переписування; шляхи в receipt відображають фактичне локальне виконання. Новий запуск пишіть в іншу теку. Команда не викликає моделей і не змінює стенд.

## Межа застосування

Продуктовий файл підключено read-only до `/stand/app/agent/tools.py`. Оракули evaluator залишаються в оригінальному `/course/app:ro`. Workflow, набори, assertions, scorer, пороги, `runs`, `tolerance` та DEFECTS повного daily не змінені. Зданий L13 `main` не змінювався. Конкретне людське review diff і мердж не зафіксовані; PR лишається draft.
