#!/usr/bin/env bash
# check-11 — PR ВЛИВАЕТСЯ НА GITHUB ОДНИМ SQUASH-КОММИТОМ.
#
# `gi-merge-method` разрешает `gh pr merge --squash` (ws#1542).
# Проверка ищет команды в действующих указаниях. Архив и инъекционные пробы
# сохраняют примеры прежнего правила и запрещённых команд.
#
# Находки — `gh pr merge` с `--merge`/`-m` или `--rebase`/`-r`, а также
# `git merge --squash`, который обходит слияние через PR. Локальный догон базы
# через `git merge -s ours` и упоминания флагов вне команд допускаются.
#
# Область — `scripts/rules-gate/corpus_scope.py` (одна на check-11 и check-12);
# архив `.claude/backup/` вне её намеренно — там отменённая норма лежит с датой.
#
# Вердикт — в КОДЕ ВЫХОДА: 0 молчит, 1 находка, 2 без предмета (`[VOID]`).
set -euo pipefail
SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(python3 "$SELF_DIR/../lib/gate_root.py" RULES_GATE_ROOT "${BASH_SOURCE[0]}")" || exit 2
cd "$root" 2>/dev/null || {
    echo "[VOID] check-11-merge-method-requires-squash — корень «$root» не открывается; обходить нечего" >&2
    exit 2
}

python3 - "$root" "$SELF_DIR" <<'PY'
import re, sys
root, here = sys.argv[1], sys.argv[2]
sys.path.insert(0, here)
import corpus_scope

files = corpus_scope.files(root)
if files is None:
    print("[VOID] check-11-merge-method-requires-squash — корень %s не git-репозиторий: "
          "область выводится из индекса, а его нет" % root)
    sys.exit(2)
rels = [rel for rel in files if not rel.endswith(("/prove.sh", "-inject.sh"))]
if not rels:
    print("[VOID] check-11-merge-method-requires-squash — область корпуса пуста "
          "(CLAUDE.md, .claude/**, scripts/*precheck*.sh, scripts/merge-readiness.sh): "
          "судить нечего, и это не «находок 0»")
    sys.exit(2)

# Граница токена: пробел, обратная кавычка, кавычка, начало/конец строки.
B = r"(?:^|(?<=[\s`'\"(]))"
E = r"(?=$|[\s`'\")])"
GH = re.compile(r"\bgh\s+pr\s+merge\b(?P<tail>[^\n]*)")
GH_BAD = re.compile(B + r"(--merge|-m|--rebase|-r)" + E)
GIT = re.compile(r"\bgit\s+merge\b(?P<tail>[^\n]*)")
GIT_BAD = re.compile(B + r"(--squash)" + E)

n_lines = n_cmd = 0
finds = []
for rel in rels:
    for i, line in enumerate(corpus_scope.lines(root, rel), 1):
        n_lines += 1
        for rx, bad, name in ((GH, GH_BAD, "gh pr merge"), (GIT, GIT_BAD, "git merge")):
            for m in rx.finditer(line):
                n_cmd += 1
                # Хвост команды — до конца код-спана, если команда в нём стоит:
                # ключ за пределами спана командой не является.
                tail = m.group("tail")
                tick = tail.find("`")
                if tick >= 0:
                    tail = tail[:tick]
                hit = bad.search(tail)
                if hit:
                    finds.append((rel, i, name, hit.group(1)))

for rel, i, name, key in finds:
    print("КРАСНОЕ ВЛИВАНИЕ В ОБХОД SQUASH PR %s:%d — `%s %s`; "
          "разрешено `gh pr merge --squash` (gi-merge-method, ws#1542)" % (rel, i, name, key))
print("корень %s; осмотрено: файлов %d, строк %d, команд вливания %d; находок %d"
      % (root, len(rels), n_lines, n_cmd, len(finds)))
sys.exit(1 if finds else 0)
PY
