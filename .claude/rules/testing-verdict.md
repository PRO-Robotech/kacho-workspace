---
name: rule-testing-verdict
description: "Чтение вердикта прогона"
---

**Архив:** `.claude/backup/testing-verdict.md`

## 0. Чтение вердикта: сначала ОБЛАСТЬ, потом причина

scope-before-cause-revision · РЕВИЗИЯ проверяемого — провенанс по образу запущенного контейнера · docker inspect образа стенда · red: причина названа без ревизии
scope-before-cause-branch-touched · тронуты ли твоей веткой упавшие пробы · git diff origin/main...HEAD -- <файл пробы> · red: регрессию ищут там, где её не могло быть
scope-before-cause-what-it-calls · к чему обращается упавшее утверждение — край, консоль, база · ЗАВЕСТИ · red: «правил вёрстку, а падал запрос к API»
second-hypothesis-without-measurement · запрещена без замера по первой; не спускайся уровнем ниже, не исчерпав верхний · ЗАВЕСТИ · red: две гипотезы, ноль замеров
red-report-names-revision · назови в нём ревизию проверяемого · ЗАВЕСТИ · red: область не установлена

## 1. Диагноз ставится по ТЕКСТУ отказа

diagnosis-from-refusal-text · по run.failures[].error.message и executions[].response.stream в out/<коллекция>.json; перечень имён шагов — не диагноз · вниманием · red: фикс по названию шага
precondition-guard-names-subject · страж предусловия: запрос не отправлен, предмет назван · TestNewmanPrecondMark_ProvenByInjection · red: отказ уборки по фантому тремя шагами позже
quote-refusal-text-in-report · процитируй текст отказа · ЗАВЕСТИ · red: не можешь процитировать — значит не читал
artifact-read-its-text-first · прочитай текст НА нём, потом объясняй картинку · ЗАВЕСТИ · red: вывод сделан из вида, цитат ноль

## Прогон на исчерпанном ресурсе — третья категория

exhausted-run-is-third-category · прогон НЕДЕЙСТВИТЕЛЕН: вердикта нет ни у одной пробы, перепрогон целиком · scripts/ci-local.sh код 3 · red: «0 находок» при ненулевом коде прочитано как зелёное
exhaustion-corrupts-inflight-git · после срыва — перепись: размер .git/index, git ls-files · wc -l против git ls-tree -r HEAD · red: эти команды | дерево выглядит исправным, неверен только граф
local-runner-exit-code-3 · коды 0 / 1 / 3 (недействителен) различаются; исчерпание — по журналу шага, не по коду инструмента · scripts/ci-local.sh · red: оборванный шаг записан в упавшие
read-dollar-question · читай $?, а не строку · echo $? после прогона · red: код 3 выглядит дословно как код 0
busy-machine-step-zero · тяжёлое — только `scripts/heavy-slot.sh <класс> -- …` (≤ 70 ГиБ, владелец 2026-10-02); 74–77 — «не выполнилось»; место — `df -h /` · heavy-slot-inject.sh; heavy-guard/prove.sh · red: тяжёлое без слота; код 76 прочитан красным
heavy-guard-is-reminder · страж heavy-guard — напоминание, не барьер: предел держит cgroup; граница — `BOUNDARY` в guard.py · heavy-guard/prove.sh · red: обход стража назван «защищено»
external-cluster-first · прогон — внешний кластер; машина лишь при недоступном (владелец 2026-10-22); полный стенд — Job-ом через `heavy-slot.sh`, `stand-report.sh` код 0 на закреплённом SHA. Независимые полный стенд и hosted CI — параллельно, оба вердикта до вливания. Если только ready запускает полный CI, ready после стенда. Kaname — одна разрешённая draft-публикация точной головы для рецензии и целевой проверки. После приёмки сборки — один hosted dispatch параллельно независимому external-only. Исключение #1361: operator cluster census → declared hosted jobs, exact source/native census/trusted producer, итог после обоих. стенд, newman, playwright, нагрузка — своё ns (`external-cluster-ns-per-run`); недоступен — лишь 69/124 проверки, `proof=` журнала слота; `--local` основания не даёт (77); нет инструмента — чинить образ, пока «не выполнилось»; маршрута нет — 77 (ws#1303), занят — 74/75; хук отправки — Job-ом; кластер — явный `--context -client`, current-context не трогать; узлы `<профиль>-client-*`; недоступен — kind слотом, новых не заводить; полоса, поднимавшая стенд, сдаёт с `residue-census` по оси kind 0 · heavy-slot-inject.sh, remote-heavy/inject.sh X, W · red: прогон на машине или `--local` при доступном кластере; вливание без полного стенда или обязательного CI; «недоступен» без proof; без --context; kind пережил сдачу
external-cluster-ns-per-run · только своё ns с лимитами: `make stand-ns-run NS=t<N>-<коротко> CMD=…` либо `stand-ns-up`/`-down`+trap (тяжёлое — `t<N>-heavy-*`), снятие той же задачей, после — census 0; ns kacho — только выкатка deploy-engineer; узел по стенду не выбирается (владелец 2026-10-09: «не запускать в NS качо а не на узлах»); адреса и кубконфиг — не в тексты (2026-10-08) · цели `stand-ns-*` в kacho; remote-heavy/inject.sh · red: прогон в ns kacho; ns пережил задачу; podAntiAffinity к стенду
session-memcap · потолок сессии и метку oomd ставит хук SessionStart (`scripts/session-memcap.sh`) и сверяет по cgroup; убийцу называет журнал oomd, не код 137 · session-memcap-inject.sh · red: MemoryMax на scope со stop; 137 засчитан oomd

## Кэш: сохраняй только на доказанно полном исходе

cache-saved-only-on-proven-complete · сохраняй только при доказанно ПОЛНОМ исходе шага; условие шага — наличие предмета, не попадание в кэш · TestCacheFillsOnTheRunThatPaidForIt · red: шаг пропущен «кэш попал», следующий — «файла нет»
cache-restore-save-split-paid-run · cache/restore и cache/save раздельно; save — по признаку полноты от самого шага · TestCacheFillsOnTheRunThatPaidForIt · red: кэш наполняет лишь прогон, которому он не нужен
cache-condition-carries-state-function · несёт функцию состояния: always(), !cancelled(), failure(); save-always не годится · TestCacheFillsOnTheRunThatPaidForIt · red: условие без функции состояния
remedy-tested-on-its-own-failure · проверено на том исходе, ради которого заведено, и на своём отказе · ЗАВЕСТИ · red: мера переворачивается ровно на нужном исходе

## 4. Проба не имеет права падать на ДОСТИЖЕНИИ СВОЕЙ ЦЕЛИ

probe-passes-on-empty-ledger · на ПУСТОМ перечне проходи, объявляя перепись «записей 0», а не падай · TestBakedLedgerInjection_AnEmptyLedgerIsTheGoalNotAFailure · red: текст отказа «ведомость пуста — проверять нечего»
fail-ability-proven-on-synthetic · ОТДЕЛЬНОЙ пробой на синтетике, объём — переписью · *_injection_test.go · red: «ноль находок» неотличимо от «ноль прочитанного»

## 5. Фикстура пробы, привязанная к снимаемому предмету, истекает вместе с ним

twin-fixture-independent-of-subject · к тому, что живёт НЕЗАВИСИМО от предмета запрета · TestCarrierPredicateSeesTheSubjectAndSpacesTheTwin · red: проба краснеет на исчезновении своей фикстуры

## Локальный прогон: тот же инструмент, версия и подготовка

local-run-same-tool-and-version · значим лишь при том же инструменте и версии (пин workflow, go.mod) и воспроизведённой подготовке шага · scripts/ci-local.sh · red: локально зелено, в конвейере красно
ci-local-installs-like-workflow · инструменты — теми же командами, что workflow; расхождение — находка · сверка ci-local.sh с .github/workflows · red: плагин из системы вместо модуля
render-provenance-of-dependencies · зависимости — в ЭТОМ клоне, не копией из соседнего · ЗАВЕСТИ · red: проба падает на утверждении, только что выполненном
runner-takes-all-arguments · берёт ВСЕ аргументы; число исполненных проверок сверено с числом запрошенных групп · TestNewmanRunnerDerivesItsCollectionSet · red: «исполнено 3, отказов 0» вместо 20
job-composition-count-run-steps · не равно «прогнал джобу»: открой объявление и посчитай шаги run: · подсчёт run: в .github/workflows · red: падает последний шаг, имя джобы — о первом
runner-prints-what-it-ran · печатай ЧТО прогнал, а не только сколько · TestNewmanRunnerDerivesItsCollectionSet · red: малое число исполненного не замечено

## Фильтр лога проверяется на одном известном падении

log-filter-verified-on-known-failure · на ОДНОМ заведомо упавшем шаге видна хотя бы одна строка текста отказа · ЗАВЕСТИ · red: видны имена упавших шагов и ни одной строки причины
read-the-file-not-the-command-output · открывай файл целиком (wc -l), а не улучшай выражение · ЗАВЕСТИ · red: префикс имени задания, tail, фоновый вызов, якорь ^ съели диагностику
pipestatus-not-pipe-exit-code · после трубы читай ${PIPESTATUS[0]} либо код из файла · TestPipefailVerdictNeverComesFromAPipe · red: «код 0» после трубы прочитан как успех
ask-which-step-failed · спроси конвейер, какой шаг упал: gh api repos/<o>/<r>/actions/jobs/<id> -q '.steps[] | select(.conclusion=="failure") | .name' · эта команда · red: локально перебраны шесть зелёных шагов

## Колонки чужого вывода — по имени, не по номеру

columns-by-name-not-position · проси поля по имени (-o jsonpath, --custom-columns, --format, --json), не режь по позиции · отсутствие awk '{print $N}' · red: пятое поле взято как возраст, а это перезапуски

## 9. Гейт судит КОММИТ, а работа лежит в ИНДЕКСЕ

pr-red-belongs-to-revision-headsha · сверяй headSha прогона с головой ветки, а не имя проверки с состоянием · TestWorkflowRunUsesTheSubjectCommit · red: красное прежней головы после починки
delta-gate-asks-the-commit · спрашивай о коммите (origin/main...HEAD); закоммить, потом прогоняй · git diff --name-only --diff-filter=A origin/main...HEAD · red: пусто при непустом рабочем дереве
asm-verdict-runs-on-head · вердикт сборки и задач — последний прогон КАЖДОГО процесса PR сборки на headSha (владелец 2026-09-24); `gh pr checks` ручного запуска не видит · `gh run list --commit <headSha>` · red: вердикт задачи поштучным прогоном
no-run-on-head-not-green · процесс PR без прогона на голове — не зелёный: запусти вручную (`git-issues.md#gi-pr-manual-dispatch`) · `gh run list` против процессов PR · red: «проверок 0» как «замечаний нет»

## Расхождение двух прогонов — разные предметы

two-runs-different-subjects · сперва — ЧТО мерил каждый (множество пакетов), потом — кто прав · ЗАВЕСТИ · red: расхождение объяснено чужой ошибкой

## Фоновая команда сообщает код обёртки

background-task-exit-code-is-wrapper · исход — из её вывода, не из уведомления; предел — по длительности предмета · grep Terminated/143/137 в файле · red: «exit code 0» при SIGTERM внутри

## 12. Правило берётся из КАНОНА, а не из формы соседних файлов

form-from-canon-not-neighbours · из документа, её объявляющего; канона нет — сказано в отчёте · TestNewMigrationOutranksEveryAppliedOne · red: на «почему так названо» ответ «как у соседних»

## Чужой предикат прогоняется дословно

foreign-predicate-run-verbatim · исполняй ДОСЛОВНО, копией строки; не пересобирай под свой шелл · ЗАВЕСТИ · red: вложение в $( ) с экранированием дало 0 вместо 18

## 14. Твой СОБСТВЕННЫЙ разборщик — тоже распознаватель

own-parser-knows-all-forms · то же требование, что к гейту: знать все законные формы · ЗАВЕСТИ · red: твоё число меньше чужого
count-forms-before-naming-number · в скольких формах предмет записывается законно и знает ли о них твоё выражение · ЗАВЕСТИ · red: пропущена многострочная форма

### Это не редкость, а РУТИНА

divergence-check-own-parser-first · СВОЙ разборщик — первым, не чужую работу · ЗАВЕСТИ · red: расхождение объяснено ошибкой автора
same-method-twice-is-not-evidence · свидетельство — только при РАЗНЫХ выражениях · ЗАВЕСТИ · red: «посчитали дважды» названо проверкой
task-gives-question-not-number · давай вопросом и требуй «перемерь» · ЗАВЕСТИ · red: число дано фактом
parser-discards-known-form · сперва — знает ли он её и ОТБРАСЫВАЕТ · ЗАВЕСТИ · red: пополнение словаря закрыло экземпляр, отбрасывание осталось
ask-parser-directly-about-input · спроси распознаватель НАПРЯМУЮ о входе, а не о его исходе · вниманием — вызов в `inject.sh` слотом · red: «не читается» при живом слове словаря = прочитано и погашено
fix-the-guard-measure-its-radius · чини охрану, не словарь; её радиус по дереву — ДО правки · ЗАВЕСТИ · red: «сузил» неотличимо от «сузил слишком сильно»

## Предикат снятия обещания знает все его формулировки

promise-removal-knows-all-forms · по ВСЕМ формулировкам; в отчёте — перечень форм и счёт по каждой · internal/repohygiene/deferredwork_test.go · red: «исправлено 4» без перечня форм

## Флаг принадлежит своей программе

flag-belongs-to-its-program · принадлежит ТОЙ программе, которой передан; у git grep отбор задаётся pathspec после -- · ЗАВЕСТИ · red: фильтр по типу, а в выводе другие типы
finding-born-from-way-of-looking · роди из дерева, не из способа смотреть: повтори свой же замер · ЗАВЕСТИ · red: обрыв head, неверная единица счёта
