#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Производитель свидетельства освобождений и сверка освобождений пакета с реестром.

ЗАЧЕМ. Реестр освобождений `docs/changes/policy.yaml` (§3) требует, чтобы
«неприменимо» опиралось на зарегистрированный предикат и на evidence, которое
этот предикат выполняет. Предикат называет ПОЛЕ и условие на его значение, но
до этого файла число поля производила строка оболочки, записанная в
`holders.yaml` каждого пакета: `git ls-files <путь> | wc -l`. Приёмка
`check-verifier` 2026-09-22 предъявила этой форме шесть опытов, и на каждом она
давала НОЛЬ, то есть освобождение:

    N1  корня пакета нет                  -> `git ls-files` молча пуст, 0
    N2  опечатка в идентификаторе пакета  -> считается чужой (пустой) путь, 0
    E1  команда исполнена в чужом клоне    -> там этих путей нет, 0
    E2  команда исполнена вне git          -> код 128 теряется в трубе, `wc` печатает 0
    H1  `hashes.design_sha256` задан, файла нет -> формула из note уже, чем записанная, 0
    I5  файл снят из индекса, коммит его несёт  -> поле читало индекс, а не коммит, 0

Все шесть — один класс: НОЛЬ НЕПРОЧИТАННОГО ДЕРЕВА ВЫДАН ЗА НОЛЬ НАХОДОК. Здесь
он закрыт устройством, а не оговоркой:

* **число есть только у прочитанного.** Вне git, в клоне без реестра, в клоне,
  чей cutover-коммит из `policy.yaml` §1 не предок ревизии, на ревизии без корня
  пакета, без манифеста пакета — числа нет вовсе: stdout пуст, код 2, причина
  строкой `[UNREAD]`. Подставить такой ответ в `$(…)` и получить «0» нельзя.
* **ревизия названа.** Дом пакетов читается `git ls-tree`/`git show` на
  коммите `--rev` (по умолчанию HEAD — коммит, который судят), индекс и рабочее
  дерево не читаются вовсе. Разрешённый SHA печатается в переписи.
* **клауза `hashes` входит в число.** Документ считается НАЗВАННЫМ, если его
  файл отслеживается в корне пакета ИЛИ его отпечаток задан в
  `hashes.<документ>_sha256` манифеста. Пустая строка в отпечатке тоже считается
  названием: отсутствие заявляется предикатом, а не изображается пустым полем.
* **ревизии линии берутся из манифеста, а не из командной строки.** Для полей
  о дереве продукта `base_sha`/`head_sha` читаются из `change.yaml` на
  названной ревизии дома, клон продукта опознаётся по своему cutover-коммиту
  (предок базы), база обязана быть предком головы. Опечатке негде случиться.
* **опечатку в самой команде ловит сверка, а не производитель.** Режим
  `verify` не исполняет строку `evidence_command` из пакета — он пересчитывает
  поле для ТОГО пакета, в каталоге которого лежит `holders.yaml`, и требует,
  чтобы записанная команда совпала с канонической формой. Команда, называющая
  чужой пакет, — находка (N2), даже если чужой пакет существует.

РЕЖИМЫ.

    applicability.py field <поле> --package docs/changes/<id> [--rev REV] [--home DIR]
        stdout — одно целое; перепись — stderr строкой [CENSUS].
    applicability.py verify [--rev REV] [--home DIR]
        сверка освобождений КАЖДОГО пакета ревизии с реестром; её зовёт
        `check-04-package-releases-reproduce.sh`.

Клон продукта: `KACHO_HOME_<ИМЯ>` (для `PRO-Robotech/kacho` ещё
`KACHO_MONOREPO`), затем `<дом>/project/<имя>`. Кандидат принимается, только
если несёт cutover-коммит своего репозитория из `policy.yaml` §1 предком базы
(имя каталога ничего не доказывает) и если голова линии опубликована. Сначала
проверяются ссылки `refs/remotes/`. После сквоша и удаления ветки в записи
репозитория нужен `pull_request` — номер PR в этом же репозитории. Производитель
берёт `refs/pull/<номер>/head` у origin и сверяет его с точным `head_sha`
манифеста. Изменившаяся или недоступная ссылка числа не даёт. Объект без
публикации и локальная ветка по-прежнему не дают числа (опыт L2 приёмки).

Коды: 0 — число произведено (verify: пакеты сверены, находок нет); 1 — находка
(форма пакета неверна; verify: освобождение не воспроизводится или ложно);
2 — дерево не прочитано, числа нет (verify: сверять нечего либо часть
освобождений пересчитать не удалось). Порядок в verify несущий: находка
объявляется раньше беспредметности, иначе одна непересчитанная строка
маскировала бы настоящую находку.
"""

import os
import re
import subprocess
import sys

try:
    import yaml
except ImportError:  # pragma: no cover — предпосылка, объявляется кодом 2
    yaml = None

EXIT_OK = 0
EXIT_FINDING = 1
EXIT_UNREAD = 2

HOME_REPO = "PRO-Robotech/kacho-workspace"
POLICY_PATH = "docs/changes/policy.yaml"
PACKAGES_ROOT = "docs/changes"
PACKAGE_PATH = re.compile(r"^docs/changes/([a-z0-9][a-z0-9.-]*[a-z0-9]|[a-z0-9])$")
SHA40 = re.compile(r"^[0-9a-f]{40}$")
PRODUCER = "scripts/change-graph-gate/applicability.py"

# Документы замысла пакета: (имя файла в корне пакета, ключ отпечатка в hashes).
ACCEPTANCE = ("acceptance.md", "acceptance_sha256")
DESIGN = ("design.md", "design_sha256")

# Поля о дереве продукта: pathspec отбора по `git diff --name-only base...head`.
DIFF_FIELDS = {
    "migrations_touched": ("*/migrations/*", "*.sql"),
    "proto_files_touched": ("*.proto",),
}
DOCUMENT_FIELDS = {
    "acceptance_documents_referenced": (ACCEPTANCE,),
    "design_documents_referenced": (DESIGN,),
    "exposure_subject_documents_referenced": (ACCEPTANCE, DESIGN),
}
LANE_FIELD = "lane_merges_in_change"
FIELDS = sorted(list(DIFF_FIELDS) + list(DOCUMENT_FIELDS) + [LANE_FIELD])


class Unread(Exception):
    """Дерево не прочитано: числа нет, и это не ноль."""


class Finding(Exception):
    """Предмет прочитан и неверен по форме."""


def census(text):
    sys.stderr.write("[CENSUS] %s\n" % text)


def git(cwd, *args, timeout=None):
    """(код, stdout, stderr). Трубы нет: код возврата не теряется."""
    try:
        out = subprocess.run(["git", "-C", cwd] + list(args),
                             capture_output=True, text=True, check=False, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, "", "git превысил срок %s с" % timeout
    except OSError as exc:
        return 127, "", str(exc)
    return out.returncode, out.stdout, out.stderr.strip()


def canonical_command(field, package):
    """Единственная форма `evidence_command`, которую принимает сверка."""
    return "python3 %s field %s --package %s --rev HEAD" % (PRODUCER, field, package)


def normalize(text):
    return " ".join(str(text).split())


# ── ДОМ ПАКЕТОВ НА НАЗВАННОЙ РЕВИЗИИ ─────────────────────────────────────────

class Home:
    """Клон дома пакетов, опознанный реестром и cutover-коммитом, на ревизии."""

    def __init__(self, home_dir, rev):
        if yaml is None:
            raise Unread("разборщик YAML недоступен — манифесты и реестр читать нечем")
        rc, top, err = git(home_dir, "rev-parse", "--show-toplevel")
        if rc != 0:
            raise Unread("%s — не git-дерево (git: %s); дом пакетов не прочитан"
                         % (home_dir, err or "код %d" % rc))
        self.top = top.strip()
        rc, sha, _ = git(self.top, "rev-parse", "--verify", "--quiet", rev + "^{commit}")
        if rc != 0:
            raise Unread("ревизия %r в %s не разрешается в коммит" % (rev, self.top))
        self.sha = sha.strip()
        self.policy = self.load_yaml(POLICY_PATH, missing=(
            "в ревизии %s нет %s — это не дом пакетов (чужой клон?)"))
        if not isinstance(self.policy, dict):
            raise Finding("%s на %s — не отображение" % (POLICY_PATH, self.sha))
        self.cutovers = {}
        for entry in self.policy.get("repositories") or []:
            if isinstance(entry, dict) and entry.get("repo"):
                self.cutovers[str(entry["repo"])] = str(entry.get("cutover_commit") or "")
        cutover = self.cutovers.get(HOME_REPO, "")
        if not SHA40.match(cutover):
            raise Finding("%s не называет cutover-коммит %s" % (POLICY_PATH, HOME_REPO))
        rc, _, _ = git(self.top, "merge-base", "--is-ancestor", cutover, self.sha)
        if rc == 1:
            raise Unread("cutover %s… не предок ревизии %s — ревизия вне DAG дома пакетов"
                         % (cutover[:12], self.sha[:12]))
        if rc != 0:
            raise Unread("cutover-коммита %s… нет в клоне %s — это не клон %s"
                         % (cutover[:12], self.top, HOME_REPO))
        self._files = None
        self.published_pulls = set()

    def load_yaml(self, path, missing):
        rc, text, _ = git(self.top, "show", "%s:%s" % (self.sha, path))
        if rc != 0:
            raise Unread(missing % (self.sha[:12], path))
        try:
            return yaml.safe_load(text)
        except yaml.YAMLError as exc:
            raise Finding("%s на %s не разбирается: %s" % (path, self.sha[:12], exc))

    def files(self):
        """Отслеживаемые пути `docs/changes/` НА КОММИТЕ, не в индексе."""
        if self._files is None:
            rc, out, err = git(self.top, "ls-tree", "-r", "--name-only", self.sha,
                               "--", PACKAGES_ROOT + "/")
            if rc != 0:
                raise Unread("ls-tree %s не прочитан: %s" % (self.sha[:12], err))
            self._files = [line for line in out.split("\n") if line]
        return self._files


class Package:
    """Пакет изменения на ревизии дома: корень, манифест, отслеживаемые файлы."""

    def __init__(self, home, package):
        match = PACKAGE_PATH.match(package or "")
        if not match:
            raise Finding("путь пакета %r не имеет формы docs/changes/<id>" % package)
        self.home = home
        self.path = package
        self.change_id = match.group(1)
        prefix = package + "/"
        self.files = [f for f in home.files() if f.startswith(prefix)]
        if not self.files:
            raise Unread("корня %s нет на ревизии %s: ноль здесь — непрочитанное "
                         "дерево, а не ноль находок" % (prefix, home.sha[:12]))
        self.manifest = home.load_yaml(prefix + "change.yaml", missing=(
            "на ревизии %s нет %s — клауза hashes не читается, числа нет"))
        if not isinstance(self.manifest, dict):
            raise Finding("%schange.yaml — не отображение" % prefix)
        if str(self.manifest.get("change_id")) != self.change_id:
            raise Finding("change_id манифеста %r не совпадает с каталогом %r"
                          % (self.manifest.get("change_id"), self.change_id))
        hashes = self.manifest.get("hashes")
        if hashes is None:
            hashes = {}
        if not isinstance(hashes, dict):
            raise Finding("%schange.yaml: hashes — не отображение" % prefix)
        self.hashes = hashes

    def document(self, spec):
        """(назван ли документ, файл отслеживается, отпечаток задан)."""
        name, key = spec
        has_file = (self.path + "/" + name) in self.files
        has_hash = key in self.hashes and self.hashes[key] is not None
        return has_file or has_hash, has_file, has_hash

    def ranges(self):
        """Репозитории манифеста с головой и, при наличии, номером PR."""
        coords = self.manifest.get("coordinates") or {}
        repos = coords.get("repositories") if isinstance(coords, dict) else None
        out = []
        for entry in repos or []:
            if not isinstance(entry, dict) or "head_sha" not in entry:
                continue
            repo, base, head = (str(entry.get("repo") or ""), str(entry.get("base_sha") or ""),
                                str(entry.get("head_sha") or ""))
            if not repo or not SHA40.match(base) or not SHA40.match(head):
                raise Finding("манифест %s: репозиторий %r назван с головой, но base/head "
                              "не 40 hex" % (self.path, repo))
            pull = entry.get("pull_request")
            if "pull_request" in entry and (type(pull) is not int or pull < 1):
                raise Finding("манифест %s: pull_request для %s должен быть целым номером PR > 0"
                              % (self.path, repo))
            out.append((repo, base, head, pull))
        if not out:
            raise Unread("манифест %s не называет ни одного репозитория с head_sha — "
                         "линии нет, диффа нет, числа нет" % self.path)
        return out


# ── КЛОН РЕПОЗИТОРИЯ ЛИНИИ ───────────────────────────────────────────────────

def clone_candidates(home, repo):
    if repo == HOME_REPO:
        return [(home.top, "дом пакетов")]
    name = repo.rsplit("/", 1)[-1]
    env = "KACHO_HOME_" + re.sub(r"[^A-Za-z0-9]", "_", name).upper()
    out = []
    if os.environ.get(env):
        out.append((os.environ[env], "$" + env))
    if repo == "PRO-Robotech/kacho" and os.environ.get("KACHO_MONOREPO"):
        out.append((os.environ["KACHO_MONOREPO"], "$KACHO_MONOREPO"))
    out.append((os.path.join(home.top, "project", name), "project/" + name))
    return out


def fetch_pull_head(home, top, repo, pull, head):
    """Читает удерживаемую GitHub голову PR, привязанную к точному SHA."""
    key = (top, repo, pull, head)
    if key in home.published_pulls:
        return None
    origins = ("https://github.com/" + repo, "git@github.com:" + repo,
               "ssh://git@github.com/" + repo)
    rc, url, _ = git(top, "config", "--local", "--get-all", "remote.origin.url")
    if rc or url.strip().removesuffix(".git") not in origins:
        return "origin клона не указывает на GitHub-репозиторий %s" % repo
    ref = "refs/pull/%d/head" % pull
    local_ref = "refs/kacho-evidence/" + ref.removeprefix("refs/")
    rc, _, err = git(top, "-c", "credential.interactive=false", "fetch", "--no-tags",
                     "--no-prune", "--no-recurse-submodules", "--no-write-fetch-head", "origin",
                     "+%s:%s" % (ref, local_ref), timeout=60)
    if rc:
        return "%s из origin не получена (git: %s)" % (ref, err or "код %d" % rc)
    rc, actual, _ = git(top, "rev-parse", "--verify", "--quiet", local_ref)
    if rc or actual.strip() != head:
        return "%s не совпадает с зарегистрированным head_sha %s…" % (ref, head[:12])
    home.published_pulls.add(key)
    return None


def resolve_line(home, repo, base, head, pull):
    """Клон, несущий cutover своего репозитория предком базы, и обе ревизии."""
    cutover = home.cutovers.get(repo, "")
    if not SHA40.match(cutover):
        raise Finding("%s §1 не называет cutover-коммит репозитория %s" % (POLICY_PATH, repo))
    rejected = []
    for path, label in clone_candidates(home, repo):
        rc, top, _ = git(path, "rev-parse", "--show-toplevel")
        if rc != 0:
            rejected.append("%s (%s): не git-дерево" % (label, path))
            continue
        top = top.strip()
        missing = [s for s in (base, head)
                   if git(top, "cat-file", "-e", s + "^{commit}")[0] != 0]
        rc, refs, _ = git(top, "for-each-ref", "--count=1", "--contains", head,
                          "--format=%(refname)", "refs/remotes/")
        publication_error = None
        if rc or not refs.strip():
            if pull is None:
                publication_error = ("голову %s… не содержит ни одна ссылка refs/remotes/ — "
                                     "не опубликована, клон конвейера её не несёт" % head[:12])
            else:
                publication_error = fetch_pull_head(home, top, repo, pull, head)
                if publication_error is None:
                    missing = [s for s in missing
                               if git(top, "cat-file", "-e", s + "^{commit}")[0] != 0]
        if missing:
            reason = "нет ревизий " + ", ".join(m[:12] for m in missing)
            if publication_error:
                reason += "; " + publication_error
            rejected.append("%s (%s): %s" % (label, top, reason))
            continue
        rc, _, _ = git(top, "merge-base", "--is-ancestor", cutover, base)
        if rc != 0:
            rejected.append("%s (%s): cutover %s… не предок базы — не клон %s"
                            % (label, top, cutover[:12], repo))
            continue
        rc, _, _ = git(top, "merge-base", "--is-ancestor", base, head)
        if rc != 0:
            raise Finding("%s: база %s… не предок головы %s… — диапазон не линия изменения"
                          % (repo, base[:12], head[:12]))
        if publication_error:
            rejected.append("%s (%s): %s" % (label, top, publication_error))
            continue
        return top
    raise Unread("клон %s с ревизиями линии не найден: %s" % (repo, "; ".join(rejected)))


# ── ПОЛЯ ─────────────────────────────────────────────────────────────────────

def measure(home, package, field):
    """(значение, перепись). Unread/Finding вместо числа, никогда не «0 по умолчанию»."""
    if field in DOCUMENT_FIELDS:
        value = 0
        parts = []
        for spec in DOCUMENT_FIELDS[field]:
            named, has_file, has_hash = package.document(spec)
            value += 1 if named else 0
            parts.append("%s: файл %s, hashes.%s %s" % (
                spec[0], "да" if has_file else "нет", spec[1], "задан" if has_hash else "нет"))
        return value, ("ревизия %s · пакет %s: отслеживаемых файлов %d · %s"
                       % (home.sha, package.path, len(package.files), " · ".join(parts)))
    if field in DIFF_FIELDS or field == LANE_FIELD:
        value = 0
        parts = []
        ranges = package.ranges()
        for repo, base, head, pull in ranges:
            top = resolve_line(home, repo, base, head, pull)
            if field == LANE_FIELD:
                rc, total, err = git(top, "rev-list", "--count", "%s..%s" % (base, head))
                rc2, merges, err2 = git(top, "rev-list", "--merges", "--count",
                                        "%s..%s" % (base, head))
                if rc != 0 or rc2 != 0:
                    raise Unread("%s: rev-list не прочитан: %s" % (repo, err or err2))
                if int(total) == 0:
                    raise Unread("%s: в %s..%s нет коммитов — знаменатель обхода ноль"
                                 % (repo, base[:12], head[:12]))
                value += int(merges)
                parts.append("%s %s..%s: коммитов %d, слияний %d"
                             % (repo, base[:12], head[:12], int(total), int(merges)))
            else:
                rc, allpaths, err = git(top, "diff", "--name-only", "%s...%s" % (base, head))
                if rc != 0:
                    raise Unread("%s: diff не прочитан: %s" % (repo, err))
                total = [p for p in allpaths.split("\n") if p]
                if not total:
                    raise Unread("%s: дифф %s...%s пуст — знаменатель обхода ноль"
                                 % (repo, base[:12], head[:12]))
                rc, picked, err = git(top, "diff", "--name-only", "%s...%s" % (base, head),
                                      "--", *DIFF_FIELDS[field])
                if rc != 0:
                    raise Unread("%s: diff с отбором не прочитан: %s" % (repo, err))
                hit = [p for p in picked.split("\n") if p]
                value += len(hit)
                parts.append("%s %s...%s: путей диффа %d, отобрано %d"
                             % (repo, base[:12], head[:12], len(total), len(hit)))
        if field == LANE_FIELD and len(ranges) > 1:
            # Линии в двух репозиториях — две полосы, лежащие рядом, даже если
            # обе линейны (опыт W4 приёмки, круг 2): каждая следующая линия —
            # ещё одно сведение.
            value += len(ranges) - 1
            parts.append("линий в %d репозиториях: сведений между ними %d"
                         % (len(ranges), len(ranges) - 1))
        return value, "ревизия дома %s · пакет %s · %s" % (home.sha, package.path, " · ".join(parts))
    raise Finding("поле %r производителю неизвестно; известные: %s" % (field, ", ".join(FIELDS)))


def cmd_field(args):
    try:
        home = Home(args.home, args.rev)
        package = Package(home, args.package)
        value, text = measure(home, package, args.field)
    except Unread as exc:
        sys.stderr.write("[UNREAD] %s\n" % exc)
        return EXIT_UNREAD
    except Finding as exc:
        sys.stderr.write("[FAIL] %s\n" % exc)
        return EXIT_FINDING
    census(text)
    sys.stdout.write("%d\n" % value)
    return EXIT_OK


# ── СВЕРКА ОСВОБОЖДЕНИЙ ПАКЕТОВ С РЕЕСТРОМ ───────────────────────────────────

def holder_owners(holders):
    """{роль: [держатели]} по полю `owner` точного множества `required_holders`."""
    table = holders.get("required_holders")
    if table is None:
        table = {}
    if not isinstance(table, dict):
        raise Finding("required_holders — не отображение")
    owners, orphans = {}, []
    for name, holder in table.items():
        owner = holder.get("owner") if isinstance(holder, dict) else None
        if owner:
            owners.setdefault(str(owner), []).append(str(name))
        else:
            orphans.append(str(name))
    return owners, orphans


def role_records(package, holders, role):
    """Следы роли в пакете: каталог с именем роли либо свидетельство её держателя."""
    coords = []
    for holder in (holders.get("required_holders") or {}).values():
        if isinstance(holder, dict) and holder.get("owner") == role and holder.get("evidence_coordinate"):
            coords.append(package.path + "/" + str(holder["evidence_coordinate"]).strip("/") + "/")
    out = []
    for path in package.files:
        inner = path[len(package.path) + 1:]
        if role in inner.split("/")[:-1] or any(path.startswith(c) for c in coords):
            out.append(inner)
    return out


def verify_package(home, predicates, roles, holders_path):
    """(находки, непрочитанное, освобождений пересчитано, есть ли раздел) по пакету.

    Каждая роль реестра обязана быть ЛИБО освобождена строкой `role_applicability`
    на своём предикате, ЛИБО держаться хотя бы одним держателем с её `owner` —
    третьего нет. Пакет без раздела не освобождает ничего и судится тем же
    правилом: у него держатель нужен КАЖДОЙ роли (опыт S1 приёмки, круг 2).
    Держатель освобождённой роли — находка сам по себе, без файлов свидетельства
    (опыт W7): точное множество называет его обязательным, а реестр — снятым.
    """
    findings, unread, done = [], [], 0
    package_path = holders_path.rsplit("/", 1)[0]
    try:
        package = Package(home, package_path)
    except (Unread, Finding) as exc:
        return ["%s: %s" % (package_path, exc)], [], 0, False
    holders = home.load_yaml(holders_path, missing="на %s нет %s")
    if not isinstance(holders, dict):
        return ["%s — не отображение" % holders_path], [], 0, False
    if str(holders.get("change_id")) != package.change_id:
        findings.append("%s: change_id %r не совпадает с каталогом %r"
                        % (holders_path, holders.get("change_id"), package.change_id))
    try:
        owners, orphans = holder_owners(holders)
    except Finding as exc:
        return findings + ["%s: %s" % (holders_path, exc)], [], 0, False
    for name in orphans:
        findings.append("%s: держатель %s без owner — роль, которую он держит, не названа"
                        % (package.path, name))
    for role in sorted(set(owners) - roles):
        findings.append("%s: держатели %s принадлежат роли %s, которой нет в review_authority"
                        % (package.path, ", ".join(owners[role]), role))
    table = holders.get("role_applicability")
    sectioned = table is not None
    if table is None:
        table = {}
    if not isinstance(table, dict):
        return findings + ["%s: role_applicability — не отображение" % holders_path], [], 0, True
    if sectioned:
        for role in sorted(roles - set(table)):
            findings.append("%s: роль реестра %s без строки role_applicability" % (package.path, role))
        for role in sorted(set(table) - roles):
            findings.append("%s: строка %s есть, роли в review_authority нет" % (package.path, role))
    for role in sorted(roles):
        where = "%s · %s" % (package.path, role)
        held = owners.get(role, [])
        if role not in table:
            if not sectioned and not held:
                findings.append("%s: ни строки role_applicability, ни держателя с этим owner — "
                                "без строки роль не освобождена, а держать её некому" % where)
            continue
        row = table[role] if isinstance(table[role], dict) else {}
        status = row.get("status")
        if status == "applicable":
            if not held:
                findings.append("%s: применима, а держателя с этим owner в required_holders нет"
                                % where)
            named = row.get("holder")
            for name in (named if isinstance(named, list) else [named] if named else []):
                if str(name) not in held:
                    findings.append("%s: строка называет держателя %r, а у роли в "
                                    "required_holders его нет" % (where, name))
            continue
        if status != "not-applicable":
            findings.append("%s: статус %r — ни applicable, ни not-applicable" % (where, status))
            continue
        pid = row.get("predicate_id")
        pred = predicates.get(pid)
        if pred is None:
            findings.append("%s: предикат %r не зарегистрирован в %s" % (where, pid, POLICY_PATH))
            continue
        if pred.get("role") != role:
            findings.append("%s: предикат %s освобождает роль %s, а не эту"
                            % (where, pid, pred.get("role")))
            continue
        field = pred.get("evidence_field")
        if row.get("evidence_field") != field:
            findings.append("%s: evidence_field %r, а предикат %s судит %r"
                            % (where, row.get("evidence_field"), pid, field))
            continue
        canonical = canonical_command(field, package.path)
        if normalize(row.get("evidence_command", "")) != canonical:
            findings.append("%s: evidence_command не в канонической форме — записано %r, "
                            "ожидается %r" % (where, normalize(row.get("evidence_command", "")),
                                              canonical))
        if held:
            findings.append("%s: освобождённая роль держит в required_holders %s — множество "
                            "называет обязательным то, что реестр снял" % (where, ", ".join(held)))
        records = role_records(package, holders, role)
        if records:
            findings.append("%s: освобождённая роль оставила в пакете записи (%s) — предмет "
                            "был, ложно освобождение" % (where, ", ".join(records)))
        try:
            value, _ = measure(home, package, field)
        except Unread as exc:
            unread.append("%s: освобождение не пересчитано — %s" % (where, exc))
            continue
        except Finding as exc:
            findings.append("%s: %s" % (where, exc))
            continue
        done += 1
        if row.get("evidence_value") != value:
            findings.append("%s: evidence_value %r, пересчитано на %s — %d"
                            % (where, row.get("evidence_value"), home.sha[:12], value))
        if pred.get("satisfied_when") != "equals" or value != pred.get("value"):
            findings.append("%s: предикат %s ложен — %s = %d, освобождает только %s %r"
                            % (where, pid, field, value, pred.get("satisfied_when"),
                               pred.get("value")))
    return findings, unread, done, sectioned


def cmd_verify(args):
    try:
        home = Home(args.home, args.rev)
    except Unread as exc:
        sys.stderr.write("[UNREAD] %s\n" % exc)
        return EXIT_UNREAD
    except Finding as exc:
        sys.stderr.write("[FAIL] %s\n" % exc)
        return EXIT_FINDING
    predicates = {}
    for p in home.policy.get("applicability_predicates") or []:
        if isinstance(p, dict) and p.get("id"):
            predicates[p["id"]] = p
    roles = set(home.policy.get("review_authority") or {})
    try:
        files = home.files()
    except Unread as exc:
        sys.stderr.write("[UNREAD] %s\n" % exc)
        return EXIT_UNREAD
    holders_files = sorted(f for f in files if re.match(r"^docs/changes/[^/]+/holders\.yaml$", f))
    with_holders = {f.split("/")[2] for f in holders_files}
    without = sorted({f.split("/")[2] for f in files
                      if re.match(r"^docs/changes/[^/]+/change\.yaml$", f)} - with_holders)
    findings, unread = [], []
    sectioned, whole, done = [], [], 0
    for path in holders_files:
        try:
            f, u, d, s = verify_package(home, predicates, roles, path)
        except (Unread, Finding) as exc:
            findings.append("%s: %s" % (path, exc))
            continue
        findings += f
        unread += u
        done += d
        (sectioned if s else whole).append(path.split("/")[2])
    census("ревизия %s · ролей реестра %d · предикатов %d · пакетов с holders.yaml %d: "
           "с разделом role_applicability %d (%s), без раздела — все роли применимы и "
           "судятся по держателям — %d (%s) · манифест без holders.yaml %d (%s), не сверены · "
           "освобождений пересчитано %d, не пересчитано %d · находок %d"
           % (home.sha, len(roles), len(predicates), len(holders_files), len(sectioned),
              ", ".join(sectioned) or "—", len(whole), ", ".join(whole) or "—",
              len(without), ", ".join(without) or "—", done, len(unread), len(findings)))
    for line in findings:
        sys.stderr.write("[FAIL] %s\n" % line)
    for line in unread:
        sys.stderr.write("[UNREAD] %s\n" % line)
    if findings:
        return EXIT_FINDING
    if not holders_files:
        sys.stderr.write("[UNREAD] ни одного пакета с holders.yaml на %s — сверять нечего, "
                         "это не «находок 0»\n" % home.sha[:12])
        return EXIT_UNREAD
    if unread:
        return EXIT_UNREAD
    return EXIT_OK


def main(argv):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    sub = parser.add_subparsers(dest="mode", required=True)
    pf = sub.add_parser("field")
    pf.add_argument("field")
    pf.add_argument("--package", required=True)
    pf.add_argument("--rev", default="HEAD")
    pf.add_argument("--home", default=os.getcwd())
    pv = sub.add_parser("verify")
    pv.add_argument("--rev", default="HEAD")
    pv.add_argument("--home", default=os.getcwd())
    args = parser.parse_args(argv)
    if args.mode == "field":
        return cmd_field(args)
    return cmd_verify(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
