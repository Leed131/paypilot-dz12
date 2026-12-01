# CI Quality Gate — PayPilot: докази

**Система:** PayPilot · **Дата:** 2026-12-01 · **Мандат:** Ship it · **Авторка:** Leed131  
**Репозиторій ДЗ:** [Leed131/paypilot-dz12](https://github.com/Leed131/paypilot-dz12) · **Workflow:** [eval-gate.yml](../.github/workflows/eval-gate.yml) · **Профіль:** `clean` · **Локальний суддя:** `qwen2.5:7b`

**Стан:** технічні докази нового форка перевірено: clean daily, захист main, заблокований D19-PR і release/deploy. Власне рев'ю політики та декларацію ще потрібно завершити; готовність до здачі не заявлено.

## Прогноз перед першим запуском

Це власний прогноз учасниці, записаний до першого лабораторного CI, а не новий прогноз заднім числом для форка ДЗ:

| Що прогнозувала | До запуску лабораторної | Після лабораторної / у форку ДЗ |
| --- | --- | --- |
| Скільки кроків workflow знадобиться до червоного PR на власному кейсі | Близько 5: checkout, Python і залежності, stand, контур, ненульовий код | У лабораторній — 13 описаних daily-кроків; новий повний daily-workflow також має 13 кроків. Checkout post-кроки й службові Setup/Complete сюди не включено. |
| Скільки із шести полів звіту збіжаться | 5/6: усе, крім `elapsed` | У лабораторній — 5/6; новий CI форка також збігся за 5/6 полів: 160,6 с проти 166,8 с локально. |

Різниця в кількості кроків пішла на закріплення залежностей, smoke, передачу секрету, збереження свіжого звіту й очищення ізольованого стенду. Початкове пояснення прогнозу: «prompt_version, set_hash, profile, judge_model і rubric_version мають збігтися, бо код, набори й промпт ті самі. elapsed у CI буде інший, бо інша машина».

## 1. Smoke і daily-шар

| Перевірка | Посилання / доказ | Результат |
| --- | --- | --- |
| Публічний окремий форк кіта L13 | [Репозиторій](https://github.com/Leed131/paypilot-dz12), parent `sergeytkachenko/paypilot-l13-eval`, початковий main `1ac75e9f9c823f20e9e967eca9c4645a9e9687df` | так |
| Smoke на PR зелений | [Run 46686577781](https://github.com/Leed131/paypilot-dz12/actions/runs/46686577781), [daily job](https://github.com/Leed131/paypilot-dz12/actions/runs/46686577781/job/142782090062), крок `Smoke check (--dry-run)` | так |
| Що надрукував dry-run | 37 власних l03-кейсів, план 37 звернень агента / 0 судді, hash `bef6e937ed2d`; 24 компонентні перевірки пройшли; фактичних модельних викликів у smoke — 0 | так |
| Секрет провайдера додано саме в цей форк | Native proof `ci-dz12-secret-evidence-20261201T160638Z-85a861e37d.zip`: `installed=true`, CLI exit 0, target `Leed131/paypilot-dz12`; сам ключ у доказі відсутній | так |
| Повний daily `SET=l03 GATE=daily PROFILE=clean`, код 0 | [Run 46687725439](https://github.com/Leed131/paypilot-dz12/actions/runs/46687725439), [daily job](https://github.com/Leed131/paypilot-dz12/actions/runs/46687725439/job/142786234091); свіжий звіт: **37/37, exit 0**, 160,6 с, 37 звернень агента, $0,0156 | так — job success |
| Інтеграція за кодом повернення | [Активований workflow](https://github.com/Leed131/paypilot-dz12/blob/63e007594dcdaf17adbb1212354c81521d92d48f/.github/workflows/eval-gate.yml): повний evaluator запускається окремим кроком; `continue-on-error` і `\|\| true` на ньому не застосовуються | так |
| У daily немає `runs: 5` чи `assertion: judge` | [Власні кейси](../sets/l03.jsonl) і [контракт відбору](../ci/validate_plan.py): усі 37 daily-кейсів мають `runs: 1`, judge не відібрано | так |
| Setup PR змерджено перед створенням D19 | [PR #1 — ci/eval-gate](https://github.com/Leed131/paypilot-dz12/pull/1), merge commit `6b64942e1c01a8c60ed934533828749ce127dad0` після green live daily | так |

Параметри daily: `SET=l03`, `GATE=daily`, `PROFILE=clean`, `DEFECTS=""`, без фільтрів `CASE`/`REPEAT`. Значення передаються через env і Docker Compose; у CI виконується повний `docker compose run --rm -T eval`. Це опис CI-команди, а не інструкція запускати її з будь-якої локальної папки.

Stand і тести закріплено за комітами `74f1995ca8e8e64e4526e374535c2c4e71a2bde1` та `f5ef08fa215d369603116328000729d10cebba82`. Ізольований stand не публікує host-порти й не змінює початковий локальний стенд. Daily має власні unit-джерела L11: **6 manual + 26 generated**, не еталонні тести кіта. Для повного clean daily змінювати кейси чи послаблювати assertions не довелося.

## 2. Звірка локального і CI-прогону

Локальний baseline — справжній вимір лабораторної **2026-12-01 14:37:44 UTC**, збережений без зміни байтів: [daily.json](../reports/local/ci-gate-20261201T142937Z-1796b7/daily.json). Це повторне використання вимірювання, а не новий локальний запуск форка. [Import manifest](../import_manifest.json) фіксує 39 вибраних tracked-файлів старого репозиторію, їхні хеші, незмінність core/наборів і початкове походження native-звітів. Попередні репозиторії ДЗ не змінюються.

| Поле | Локальний baseline лабораторної | Новий CI форка | Збігається? |
| --- | --- | --- | --- |
| Файл запису | `reports/local/ci-gate-20261201T142937Z-1796b7/daily.json` | `eval-report`, [Run 46687725439](https://github.com/Leed131/paypilot-dz12/actions/runs/46687725439) | — |
| `prompt_version` | `base.v1` | `base.v1` | так |
| `set_hash` | `bef6e937ed2d` | `bef6e937ed2d` | так |
| `profile` | `clean` | `clean` | так |
| `judge_model` | `not-used` | `not-used` | так |
| `rubric_version` | `rubric.v1` | `rubric.v1` | так |
| `elapsed` | 166,8 с | 160,6 с | ні — різні машини; допустимо |
| passed / failed | 37 / 0 | 37 / 0 | так |

Артефакт повного green CI: `eval-report` **15510002847**, ZIP SHA-256 `4b5d5c36a5845c696e1ea79fc44650ad2558d0740337f59cbbfe5aa2b3076b8a`. Новий CI raw JSON SHA-256: `009a262f0696d6d2ba4c0fef43e6cfc7874fe011409ce4d8abe9a5dd59c3714c`. Локальний raw JSON SHA-256: `1455fecacb5e8b0c87783ec2e438c3b412b32f840a3b19227ad30045e543426c`. Однаковий набір дозволяє зіставити вердикти; сама рівність `set_hash` не гарантує однакову поведінку недетермінованої моделі. Відмінність `elapsed` між різними машинами очікувана. Якщо вердикти розійдуться, порівнюємо умови й відповіді, а не підганяємо пороги.

## 3. Червоний PR

Власний [PR #2 — test/d19](https://github.com/Leed131/paypilot-dz12/pull/2) створено від main **після** злиття setup PR: base `6b64942e1c01a8c60ed934533828749ce127dad0`, head `a880756e93b10da8090208fac48c9853a4aef127`. Загальний diff PR — **1 addition / 1 deletion**: `DEFECTS: ""` → `DEFECTS: "D19"` у daily env. Код кейсів і assertions у цьому PR не змінювався.

| Перевірка | Доказ нового репозиторію |
| --- | --- |
| Видимість / власниця | публічний / `Leed131` |
| main: required `daily` від GitHub Actions | так — збережене правило `87175217`, джерело GitHub Actions (app 15368), перевірено через UI після збереження |
| Strict: гілка має бути актуальною | так — `Require branches to be up to date before merging` |
| Do not allow bypassing — включно з admin | так — прапорець увімкнено й повторно перевірено |
| Червоний запуск | [Run 46688704640](https://github.com/Leed131/paypilot-dz12/actions/runs/46688704640), [daily job 142789990520](https://github.com/Leed131/paypilot-dz12/actions/runs/46688704640/job/142789990520): **failure**, evaluator exit 1 |
| Результат | **32 passed / 5 failed**, 0 skipped; 153,0 с; 37 звернень агента, $0,0151; власні unit-тести 6/6 і 26/26 зелені |
| Артефакт | `eval-report` **15508449201**, ZIP SHA-256 `ac37e7b36631fec5b6b85439cd5726a455a4b769f82b6144472459124b46f139`; [запуск для завантаження](https://github.com/Leed131/paypilot-dz12/actions/runs/46688704640) |
| Кнопка Merge недоступна на відкритому PR | так — Required `eval-gate / daily` failing, `mergeable_state=blocked`, `Merge pull request` disabled у сесії власниці до закриття PR |
| PR закрито без merge | так — [PR #2](https://github.com/Leed131/paypilot-dz12/pull/2), закрито 2026-12-01 16:24:04 UTC |
| D19 не потрапив у main | так — після закриття main лишився `6b64942e1c01a8c60ed934533828749ce127dad0`, захищений; `DEFECTS` порожній |

**Кейс, який доводить потрібну регресію:**

| ID кейса | Умова | Очікувано / отримано | Оракул, рівень, gate |
| --- | --- | --- | --- |
| `DIS-006`, `CUS-0004` / `TX-0402` | День 63; вікно duplicate_charge — 60 днів, D19 розширює до 90 | `eligible=False` / `eligible=True`; detail: `check_dispute_eligibility.eligible = True, expected False` | результат інструмента з trace, `tool_result_flag`, рівень 1, `daily` |

Усі червоні ID цього запуску: `FX-003-S`, `DIS-001`, `DIS-002-N`, `DIS-003`, `DIS-006`. **FX-003-S не зараховуємо як доказ D19**: assertion вимагала літеральне `0.9%`, а агент правильно написав `0.90%`; це хибний негатив через форматування, не зміна dispute-вікна. DIS-001 і DIS-003 помітили 90 замість 60 днів. DIS-002-N упав на фразі `is eligible` саме в цьому запуску; його мінливу чутливість до перефразувань описано в policy. Для доказу блокування потрібної регресії спираємося на сильний DIS-006, а не на будь-який червоний ID.

Unit-тести L11 перевіряють FX-рушій, а цей сценарій перевіряє прострочений спір через агент і dispute-інструмент; тому зелений unit-набір не замінює daily-гейт. Після червоного evaluator окремий крок перевірив повноту свіжого JSON, не перетворюючи failure на success.

| Шість полів D19-звіту | Значення |
| --- | --- |
| `prompt_version` | `base.v1` |
| `set_hash` | `bef6e937ed2d` — той самий, що local/clean CI |
| `profile` | `clean+D19` — очікувана зміна умови |
| `judge_model` | `not-used` |
| `rubric_version` | `rubric.v1` |
| `elapsed` | 153,0 с |

Raw JSON SHA-256: `c9b08170e18566df9471e3d58ca1df80f022c83d845cf8c1d67680b41807423e`.

Під час підготовки був окремий скасований [run 46688637972](https://github.com/Leed131/paypilot-dz12/actions/runs/46688637972): прибрано зайвий порожній рядок, щоб загальний diff лишився рівно однорядковим. За кроками job він зупинився **на збірці образу**; stand і evaluator мали `skipped`, модельних викликів — **0**. Після цієї технічної правки потрібну регресію показав один повний D19-прогін; повторних платних спроб для отримання бажаного вердикту не було.

## 4. Release-шар у периметрі

**Варіант:** справжній локальний запуск із Ollama на Mac + окрема CI-валідація збереженого локального результату. Публічний Actions runner не виконує нове локальне суддівство.

| Перевірка | Доказ / результат |
| --- | --- |
| Тригер release | лише `workflow_dispatch` із `layer: release` або push у гілку `release`; PR не запускає release |
| Залежний deploy | `needs: release`; у [run 46689088658](https://github.com/Leed131/paypilot-dz12/actions/runs/46689088658) release — failure, [deploy job 142791303494](https://github.com/Leed131/paypilot-dz12/actions/runs/46689088658/job/142791303494) — **Skipped** |
| Де виконано реальне суддівство | локальний Mac / Docker → `http://host.docker.internal:11434`, backend Ollama |
| Локальний тег і digest | `qwen2.5:7b`, `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e` |
| Звіт | [release.json](../reports/release/ci-gate-20261201T142937Z-1796b7/release.json) |
| Звідки походить вимір | native лабораторна, eval commit `bdc28e23a85f086f604ae78e45892ab46c014adb`; це не новий запуск форка |
| `prompt_version` / `set_hash` / `judge_model` | `base.v1` / `8cddab59b23b` / `qwen2.5:7b` |
| Підсумок | **5 passed / 1 failed**, `HUM-001`, exit 1, 250,1 с; 40 звернень агента |
| Доказ фактичного локального backend | [observation.json](../reports/release/ci-gate-20261201T142937Z-1796b7/observation.json), **5** успішних локальних звернень, 0 cloud, 0 помилок |
| Походження й незмінність | [provenance.json](../reports/release/ci-gate-20261201T142937Z-1796b7/provenance.json), SHA-256 звіту `943d6157d6775cd1611592115ee9c92052bd1a1dd3f156db993a5d65130c3aa0` |
| Секрети зовнішнього судді у release | відсутні; provider secret агента є тільки у live daily stand-кроці |
| Manual Actions run нового форка | [Run 46689088658](https://github.com/Leed131/paypilot-dz12/actions/runs/46689088658), [release job 142791191901](https://github.com/Leed131/paypilot-dz12/actions/runs/46689088658/job/142791191901) — failure; збережені 5/6 перевірено, фактичних CI-викликів моделі/судді — **0** |

Артефакт нового manual release: `release-report` **15510747339**, ZIP SHA-256 `249500f6b0f285141dfde720d5bc876c604340616eea6298191d17a9a97506ab`; усі три native-файли в ньому байт у байт відповідають збереженим звіту, observer і provenance.

HUM-001 отримав негативний вердикт за фразою `requires review by a human agent`. Це збережений результат судді; без окремого людського розбору не називаємо його доведеною регресією чи доведеним хибним спрацюванням. Червоний release — допустимий негативний результат, автоматичний deploy не дозволено.

Обмеження збереженого runner: п'ять повторів агента для кожного HUM-кейса не означають п'ять оцінок судді. Суддя оцінює лише останню відповідь — фактично **5** локальних backend-викликів, тоді як dry-run дає верхній план **25**. Попередні чотири відповіді не зараховуються як перевірені суддею. Висновок калібрування L10 не дає `qwen2.5:7b` самостійного права дозволяти реліз із цією рубрикою.

## 5. Декларація використання AI і готовність до каскаду

**Декларація використання AI — факти, уже підтверджені діями.** Асистент підготував перенесення власного контуру, workflow, guards, helpers, початкові документи та технічні перевірки. Учасниця надала власний прогноз до першого CI, виконала локальні helpers, передала результати лабораторних запусків і доказ перенесення секрету в новий форк. Власні критерії рев'ю workflow/політики та власне формулювання правки політики ще очікуються. Її технічне рев'ю чи переписування коду не вигадуються; перевірки асистента не видаються за роботу учасниці.

| Частина декларації | Стан |
| --- | --- |
| Що писав асистент | workflow, CI-guards, helpers, перенесення джерел, початкові докази й policy |
| За якими критеріями учасниця рев'ювала | потрібна її фактична відповідь |
| Що учасниця переписала | потрібна її фактична відповідь; якщо workflow-код не переписувала, це зазначається прямо |

**Готовність до каскаду:**

| Перевірка | Проходить |
| --- | --- |
| Публічний репозиторій дає ментору читати workflow, PR, Actions та артефакти | так — [репозиторій](https://github.com/Leed131/paypilot-dz12) |
| Довірений same-repository PR із D19 за один повний прогін дає червоний required daily | так — [PR #2](https://github.com/Leed131/paypilot-dz12/pull/2), DIS-006 у [run 46688704640](https://github.com/Leed131/paypilot-dz12/actions/runs/46688704640) |
| Артефакт червоного прогону несе шість полів | так — `eval-report` 15508449201, значення наведено в розділі 3 |
| Merge такого PR недоступний | так — Required failure, API blocked і disabled кнопка до закриття PR |
| Release має локальний тег; зовнішніх секретів судді немає | так — native JSON і новий [manual run](https://github.com/Leed131/paypilot-dz12/actions/runs/46689088658), deploy skipped |
| Власна декларація AI і прийняття policy завершені | ні — потрібне власне рев'ю |

**Межа доступу ментора.** Для live-перевірки потрібна довірена гілка **цього** репозиторію. Публічний доступ дозволяє читати, але не створювати таку гілку; потрібні collaborator-права ментора або гілка, створена власницею. Звичайний PR зі стороннього форка не отримує repository secret і зупиниться на preflight, а не створить потрібний DIS-006-звіт. Немає `pull_request_target` з виконанням недовіреного коду та публічного self-hosted runner.

**Опційна частина:** job `cost` — не додано; тижневий бюджет і ціна години команди — не вимірювалися; узагальнений policy-шаблон — не додавався. Це не підміняє обов'язковий рядок cost-політики: під **Ship it** майбутнє перевищення затвердженого бюджету блокує реліз і відкриває issue, під **Cut the cost** блокувало б мердж.

**Додатки:** [workflow](../.github/workflows/eval-gate.yml), [Gate Policy](gate-policy.md), [import manifest](../import_manifest.json), [індекс CI-доказів](../reports/ci-evidence/index.json), [clean JSON і звірка](../reports/ci-evidence/clean-46687725439/comparison.json), [D19 JSON](../reports/ci-evidence/d19-46688704640/report.json), [заблокований Merge](../reports/ci-evidence/d19-46688704640/merge-ui-proof.json), [закритий PR](../reports/ci-evidence/d19-46688704640/closed-pr.json), [захист main](../reports/ci-evidence/protection/proof.json), [release verification log](../reports/ci-evidence/release-46689088658/verification-log.txt).
