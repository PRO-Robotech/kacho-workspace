#!/usr/bin/env bash
# check-23 — «ПЕРЕПИСЬ — ПОТОМ МАССОВО» ПРОВЯЗАНА (ws#1110; прежде — красный CI одним кругом,
# ws#1063): правило, архив, протокол обоих концов, база, шаблон волны, ci-watcher и механизмы.
#
# ОСНОВАНИЕ. Решение владельца 2026-10-16 дословно: «никогда нельзя решать проблемы по одному,
# сначала делается перепись, потом фиксится, потом прогоняется тесты на внешнем кластере, потом
# в master ci» (цитата целиком — архив правила, раздел ws#1110); прежнее 2026-10-13 — там же.
#
# ОСИ (каждая — своя находка с координатой). Якоря — САМО требование, а не ключ
# (`testing.md#anchor-judges-substance-not-key`); текст читается без переносов (`flat`).
#   A. правило `ai-tooling.md` несёт `at-red-ci-one-round`: перепись завершённых заданий,
#      цитата до класса, одна сборка, срок первого результата целевой проверки,
#      одна голова и независимые полные проверки параллельно; архив — обе цитаты и числа замеров;
#   B. база диспетчера: §6 «Красный конвейер» — тот же порядок, строка «Волна» — CI MR эпика
#      после каждой волны, §4 — «идёт» при уже красном и класс не раньше цитаты, §7 — признаки
#      нарушения на красном и блок event тем же заходом, §8а п.1 — пробой после волны;
#   C. шаблон `wave.js`: порядок в итоге каждого красного; параллельные чтения с
#      общим барьером до ready и вливания, сохранённый staged маршрут операторов;
#      посадка — `--stand-report` (демон вливания и перепись); схождение и CI MR эпика
#      ПОСЛЕ вливания (каскада, ws#1152); поведение
#      доказывает `scripts/wave-template-inject.sh` — разделы ws#1063 и ws#1110 обязаны быть;
#   D. `ci-watcher`: цитата до класса, среда — один перезапуск, перепись завершённых
#      без выдачи полного вердикта, одна сборка и срок первого результата целевой проверки;
#   E. протокол `CLAUDE.md`; `testing-verdict.md` — независимые полные вердикты,
#      сохранённые зависимости ready и операторов; `testing-load.md` — входы до замера;
#   F. механизмы: `ci-read.sh` — красное при идущих код 3; ci.yaml гонит
#      `stand-report-inject.sh` — разбором YAML: строкой `run` включённого шага, не
#      комментарием и не `|| true`; `landing-precheck.sh` судит `--stand-report`.
#
# ПРЕДПОСЫЛКА (VOID, код 2): все носители есть в дереве.
# Коды: 0 — находок нет; 1 — находка с координатой; 2 — предмета нет.
set -uo pipefail

name="$(basename "${BASH_SOURCE[0]}" .sh)"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_lib.sh
. "$here/_lib.sh"
root="$(tooling_gate_workspace_root)" || exit 2

python3 - "$root" "$name" <<'PY'
import os, re, sys
root, name = sys.argv[1], sys.argv[2]
RULE = '.claude/rules/ai-tooling.md'
ARCH = '.claude/backup/ai-tooling.md'
BASE = '.claude/agents/dispatcher.md'
CIW = '.claude/agents/ci-watcher.md'
WAVE = '.claude/workflows/wave.js'
PROBE = 'scripts/wave-template-inject.sh'
PROTO = 'CLAUDE.md'
TV = '.claude/rules/testing-verdict.md'
LOAD = '.claude/rules/testing-load.md'
CIR = 'scripts/ci-read.sh'
SR = 'scripts/stand-report.sh'
CIY = '.github/workflows/ci.yaml'
LP = 'scripts/landing-precheck.sh'
QUOTE13 = ('Мы при прогоне через мастер си узнаваем где ошибок мы исправляем их и проверяем все '
           'точечно без ci или опять гоним через мастер си ?')
QUOTE16 = ('никогда нельзя решать проблемы по одному, сначала делается перепись, потом фиксится, '
           'потом прогоняется тесты на внешнем кластере, потом в master ci. Если найдены ошибки так '
           'же сначала перепись ошибок, массовое решение, дальше проверка только того что было '
           'красное, если все зеленое на внешнем кластере гонится весь прогон и в CI')


def void(msg):
    print('[VOID] %s — %s' % (name, msg), file=sys.stderr)
    sys.exit(2)


def flat(t):
    return re.sub(r'\s+', ' ', t)


texts = {}
for p in (RULE, ARCH, BASE, CIW, WAVE, PROBE, PROTO, TV, LOAD, CIR, SR, CIY, LP):
    try:
        texts[p] = open(os.path.join(root, p), encoding='utf-8').read()
    except OSError:
        void('носителя %s нет: судить нечего' % p)
finds = []


def need(where, text, frags, what):
    t = flat(text)
    for f in frags:
        if f not in t:
            finds.append('%s: %s — не найдено «%s»' % (where, what, f))


def unit(text, start, stop_re):
    """Норма от якоря до начала следующей единицы (строка-норма, заголовок, пункт, строка таблицы)."""
    k = text.find(start)
    if k < 0:
        return ''
    m = re.compile(stop_re).search(text, k + len(start))
    return text[k:m.start() if m else len(text)]


# A. правило и архив.
r = texts[RULE]
line = unit(r, '\nat-red-ci-one-round · ', r'\n(?:\n|#|[a-z][a-z0-9-]* · )')
if not line:
    finds.append('%s: нормы at-red-ci-one-round нет' % RULE)
else:
    need(RULE, line, ['перепись — потом массово, для любой проблемы — полосы, сборки, хука, стенда, CI',
                      'При красном перепиши все уже завершённые задания затронутого набора. Идущие отдельно (`ci-read.sh` код 3)',
                      'Класс корня — после цитаты отказа',
                      'Среда с двумя признаками — один перезапуск без полосы',
                      'Все корни — исполнителям классов, одной сборкой',
                      'Только бывшее красным — на внешнем кластере (`stand-report.sh --of`), первый предметный результат — цель 10 минут от запуска',
                      'Целевой зелёный — закрепи один SHA для полного прогона и одной публикации',
                      'Независимые полный внешний стенд и CI — параллельно на одном SHA',
                      'Вливание — только со всеми полными доказательствами той же головы (`landing-precheck.sh --stand-report`)',
                      'Два красных CI подряд — стоп, разбор паритета',
                      'После каждой волны — CI MR эпика и пробное схождение',
                      'Событие и блок `event` — одним заходом',
                      'tooling-gate check-23',
                      'red: правка до переписи, корни по одному, разные SHA у полных проверок, вливание без полного доказательства, третья отправка CI, класс без цитаты'],
         'at-red-ci-one-round без требования')
need(ARCH, texts[ARCH], [QUOTE13, '«Запиши в рул и запомни что бы компакция не убила память»',
                         '#779, #781, #783, #3201, #3203', 'kaname 24 проверки, kacho 74, 40–90 мин',
                         '(~1,5 ч)', 'круг починки стоил 5–7 ч вместо 2–2,5',
                         QUOTE16, 'kacho#3259 прошёл 5 полных кругов CI по 52–63 мин'],
     'архив: цитаты владельца 2026-10-13 и 2026-10-16 и замеры')

# B. база диспетчера.
b = texts[BASE]
row = unit(b, '\n| Красный конвейер | ', r'\n')
if not row:
    finds.append('%s: строки «Красный конвейер» §6 нет' % BASE)
else:
    need(BASE, row, ['Перепись — потом массово (`ai-tooling.md#at-red-ci-one-round`)',
                     '`ci-watcher` сразу переписывает все завершённые задания, идущие отдельно (`ci-read.sh` код 3)',
                     'Класс корня (продукт · проба · среда · прибор) — лишь после цитаты',
                     'Среда с двумя признаками (§4) — один перезапуск без полосы',
                     'все корни — исполнителям их классов параллельно',
                     'ОДНОЙ сборкой `git-operator` (`--no-ff`)',
                     'только бывшее красным — на внешнем кластере (`stand-report.sh --of`), первый предметный результат — цель 10 минут',
                     'целевой зелёный — закрепи один SHA и одну публикацию',
                     'Независимые полный внешний стенд и CI — параллельно на одном SHA',
                     'вливание требует всех полных доказательств (`landing-precheck.sh --stand-report`)',
                     'два красных CI подряд — стоп, разбор паритета, третьей отправки нет'],
         'строка «Красный конвейер» §6')
wrow = unit(b, '\n| Волна | ', r'\n')
if not wrow:
    finds.append('%s: строки «Волна» §6 нет' % BASE)
else:
    need(BASE, wrow, ['после КАЖДОЙ влитой волны — полный CI MR эпика и пробное схождение (отпечатки пакета, недостающие записи ролей и событий; записи ролей — по ходу, на сведённом)'],
         'строка «Волна» §6')
need(BASE, unit(b, '\n- Неполон, если:', r'\n- '), ['диагноз или класс корня раньше цитаты текста отказа'],
     '§4 «Неполон»: класс корня раньше цитаты')
need(BASE, unit(b, '\n- Три исхода:', r'\n- '), ['«ещё идут» — состояние, не отказ, и при уже красном (`ci-read.sh` код 3). Перепиши уже завершённые, идущие отметь отдельно. Частичная перепись — не полный вердикт.'],
     '§4 «Три исхода»: идёт при уже красном')
need(BASE, b, ['событие опубликовано — блок `event` записи к факту тем же заходом'], '§7: событие и блок event')
need(BASE, unit(b, '\n- Волна не сдана без сборки.', r'\n'),
     ['правка до переписи готовых заданий, починки по одному, разные SHA у полных проверок',
      'ready без обязательного стенда и вливание без всех полных доказательств той же головы',
      'третья отправка после двух красных CI подряд'],
     '§7: признаки нарушения на красном')
need(BASE, unit(b, '\n1. Пилот «код сразу»', r'\n\d+\. '),
     ['замысел и запись схождения — окончательно перед PR эпика в `main`, пробой — после каждой волны (§6)'],
     '§8а п.1: пробой — после каждой волны')

# C. шаблон волны.
w = texts[WAVE]
need(WAVE, w, ["const RED_ROUND = 'перепись — потом массово (ai-tooling.md#at-red-ci-one-round)",
               'полный вердикт CI по завершении ВСЕХ заданий (ci-read код 3 при красном и идущих)',
               'класс корня — лишь после дословной цитаты отказа, среда с двумя признаками — один перезапуск без полосы',
               'все корни — исполнителям их классов параллельно, ОДНОЙ сборкой',
               'проверка — только бывшее красным на внешнем кластере (stand-report.sh --of), первый результат — цель 10 минут',
               'независимые полный внешний стенд и CI — параллельно на одном SHA',
               'одна отправка закреплённой головы',
               'два красных CI подряд — стоп и разбор паритета',
               "const redOf = r => ciState(r) === 'red' ? { redRound: RED_ROUND } : {}",
               '...redOf(ci), errors', '...(ciRedGate ? { redRound: RED_ROUND } : {})',
               "const STAND = D + '/stand.json'",
               'без остановки на первом красном',
               "if (!stand || stand.code !== 0) return {",
               "...(stand && stand.code === 1 ? { redRound: RED_ROUND } : {})",
               "' --stand-report ' + STAND + ' --stand-expect ' + STAND_EXP,",
               " --head ' + asm.head + ' --expect ' + STAND_EXP + '",
               'Это черновик для рецензента и целевых проверок',
               'повторный dispatch для неопределённой отправки запрещён',
               'if (!hosted || hosted.head !== asm.head || hosted.code !== 0 || !Array.isArray(hosted.runIds)',
               'rd.code !== 0 || rd.head !== asm.head',
               'if (!external || external.head !== asm.head || external.code !== 0)',
               'if (!clusterStage || clusterStage.code !== 0 || clusterStage.head !== local.head)',
               "const epicMr = landedOk && !!A.epic && A.epic !== 'main'",
               'пересчитай отпечатки пакета изменения и дай перечень недостающих записей ролей и событий',
               'без ожидания: код 3 (идёт) — законный исход'],
     'провязка переписи и стенда')
i_draft = w.find("label: 'mech:kaname-publish:' + round")
i_review = w.find("if (!wr || wr.verdict !== 'accept') return {")
i_external = w.find('const [external, hosted] = await Promise.all([')
i_join = w.find('const [stand, ciReadout] = await Promise.all([readStand(), readCi()])')
i_stand = w.find('if (!stand || stand.code !== 0) return {', max(0, i_join))
i_ready, i_land = w.find("label: 'mech:ready'"), w.find('const alStart = await agent(')
if not (0 <= i_draft < i_review < i_external < i_join < i_stand < i_ready < i_land):
    finds.append('%s: независимые прогоны не сведены до барьера стенда, ready и посадки' % WAVE)
im, itc, iec = w.find("label: 'mech:cascade'"), w.find("label: 'trial-convergence'"), w.find("label: 'mech:ci-epic'")
if not (0 <= im < itc and im < iec):
    finds.append("%s: пробное схождение и чтение CI MR эпика не стоят в теле ПОСЛЕ шага вливания" % WAVE)
need(PROBE, texts[PROBE], ["console.log('== красный CI — одним кругом; после волны — пробное схождение и CI MR эпика (ws#1063)')",
                           "console.log('== внешний стенд и CI параллельно: два вердикта одной головы до посадки')",
                           "console.log('== Kaname: exact-head external and draft-hosted in parallel, both before landing')",
                           'mutant "пробного схождения после волны нет (ws#1063)"',
                           'mutant "CI MR эпика после волны не читается (ws#1063)"',
                           'mutant "починки поштучно (ws#1063, ws#1110)"',
                           'mutant "класс до цитаты (ws#1063)"',
                           'mutant "среда — полосой починки (ws#1063)"',
                           'mutant "проверка починки — через CI (ws#1110)"',
                           'mutant "полный CI судится до конца заданий (ws#1110)"',
                           'mutant "чтения стенда и CI снова последовательны"',
                           'mutant "Kaname ждёт внешнего отчёта до запуска GitHub"',
                           'mutant "стенд не судится (ws#1110)"',
                           'mutant "отчёт стенда не в посадке (ws#1110)"'],
     'поведение доказывается исполнением шаблона')

# D. ci-watcher.
need(CIW, texts[CIW], ['класс корня (продукт · проба · среда · прибор) называется только ПОСЛЕ цитаты отказа, класс без цитаты — не класс',
                       'корень среды с двумя признаками — один перезапуск (rerun), без полосы починки',
                       'Сразу перепиши готовые задания, идущие отдельно (`ci-read.sh` код 3), пополняй до полного вердикта',
                       'все починки — ОДНОЙ сборкой',
                       'Затем только бывшее красным на внешнем кластере, первый предметный результат — цель 10 минут от запуска',
                       'Целевой зелёный — один SHA и одна публикация',
                       'Независимые полный внешний стенд и CI — параллельно на одном SHA',
                       'Для вливания нужны все полные доказательства этой головы'],
     'triage и заказ на K корней')

# E. протокол обоих концов и правило внешнего кластера.
pr = unit(texts[PROTO], '\n## Перепись — потом массово\n', r'\n## ')
if not pr:
    finds.append('%s: раздела «Перепись — потом массово» нет' % PROTO)
else:
    need(PROTO, pr, ['1. При красном перепиши все уже завершённые задания затронутого набора',
                     '2. Все найденные корни — одной сборкой',
                     'первый предметный результат — цель 10 минут от запуска',
                     '3. Целевой зелёный — закрепи один SHA для полного прогона и одной публикации',
                     'Независимые полный внешний стенд и CI — параллельно на одном SHA',
                     'Если полный CI запускается только событием ready, сначала стенд',
                     '4. Ready требует полного стенда, вливание — всех полных доказательств той же головы'],
         'раздел протокола «Перепись — потом массово»')
need(TV, unit(texts[TV], '\nexternal-cluster-first · ', r'\n'),
     ['полный стенд — Job-ом через `heavy-slot.sh`, `stand-report.sh` код 0 на закреплённом SHA',
      'Независимые полный стенд и hosted CI — параллельно, оба вердикта до вливания',
      'Если только ready запускает полный CI, ready после стенда',
      'Kaname — одна разрешённая draft-публикация точной головы для рецензии и целевой проверки',
      'После приёмки сборки — один hosted dispatch параллельно независимому external-only',
      'Исключение #1361: operator cluster census → declared hosted jobs, exact source/native census/trusted producer, итог после обоих'],
     'external-cluster-first: два полных вердикта и зависимые маршруты')
need(LOAD, unit(texts[LOAD], '\nload-number-carries-its-landing · ', r'\n'),
     ['до дорогого замера закрепи SHA, спецификацию пробы, SQL и схему, команды запуска, профиль ресурсов, образ инструмента и входные данные',
      'Рядом с числом — посадка и отпечатки входов',
      'Изменился вход — повтори затронутый замер'],
     'testing-load: входы до дорогого замера')

# F. механизмы.
need(CIR, texts[CIR], ['if [ "$REDN" -gt 0 ] && [ "$PENDING_ANY" -eq 0 ]; then code=1; v=red',
                       'перепись завершённых доступна, полный итог по завершении ВСЕХ'],
     'красное при идущих — код 3, завершённые доступны')
# ci.yaml — разбором YAML, не текстом: команда в `run` шага задания, строкой кода (не
# комментарием, не `|| true`), шаг и задание не выключены литералом, отказ не проглочен.
try:
    import yaml
    ci = yaml.safe_load(texts[CIY])
except ImportError:
    void('нет python3-yaml — шаги %s не разобрать' % CIY)
except yaml.YAMLError as e:
    ci = None
    finds.append('%s: не разбирается как YAML (%s)' % (CIY, str(e)[:120]))
OFF = {'false', '${{ false }}', '${{false}}'}  # `if: false` YAML разбирает в bool: сравнение — по str().lower()


def off(x):
    return str(x).strip().lower() in OFF


SRI = re.compile(r'^(?:[A-Za-z_][A-Za-z0-9_]*=\S+\s+)*bash scripts/stand-report-inject\.sh$')
runs = 0
if isinstance(ci, dict) and isinstance(ci.get('jobs'), dict):
    for jk, job in ci['jobs'].items():
        if not isinstance(job, dict) or off(job.get('if', '')) or job.get('continue-on-error') is True:
            continue
        for st in job.get('steps') or []:
            if (not isinstance(st, dict) or not isinstance(st.get('run'), str)
                    or off(st.get('if', '')) or st.get('continue-on-error') is True):
                continue
            if any(SRI.match(l.strip()) for l in st['run'].splitlines()):
                runs += 1
if ci is not None and runs == 0:
    finds.append('%s: конвейер гонит доказательство отчёта стенда — ни один включённый шаг задания не исполняет '
                 '`bash scripts/stand-report-inject.sh` строкой своего `run`' % CIY)
need(LP, texts[LP], ['--stand-report) STAND_REPORT=', '"check", sr, "--head", head'], 'посадка судит отчёт стенда')

print('[CENSUS] %s: носителей осмотрено %d (правило, архив, база, ci-watcher, шаблон, проба шаблона, протокол, '
      'testing-verdict, testing-load, ci-read, stand-report, ci.yaml, landing-precheck); находок %d' % (name, len(texts), len(finds)))
for f in finds:
    print('[FAIL] %s — %s' % (name, f), file=sys.stderr)
if finds:
    sys.exit(1)
print('[PASS] %s — перепись — потом массово провязана: правило и архив, протокол, §4/§6/§7/§8а базы, '
      'параллельные полные проверки и барьер посадки в wave.js, ci-watcher, ci-read, stand-report, входы замера' % name)
PY
