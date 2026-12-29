# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import zipfile
from pathlib import Path

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from terminology.loinc_importer import SOURCE_LICENCE
from terminology.models import LoincAnswerList, LoincTerm, Source

FIXTURE = Path(__file__).parent / "fixtures" / "loinc_synthetic"


def run(path, version="TEST-1"):
    call_command("import_loinc", str(path), release_version=version)


def make_zip(tmp_path, prefix=""):
    target = tmp_path / "Loinc_synthetic.zip"
    with zipfile.ZipFile(target, "w") as archive:
        archive.write(FIXTURE / "Loinc.csv", f"{prefix}LoincTable/Loinc.csv")
        for path in (FIXTURE / "AccessoryFiles").rglob("*.csv"):
            archive.write(path, f"{prefix}{path.relative_to(FIXTURE)}")
    return target


# scenario: terminology-reference-data::loinc-release-read-from-the-official-layout-without-symlink
def test_official_folder_layout_without_root_table(db, tmp_path):
    (tmp_path / "LoincTable").mkdir()
    (tmp_path / "LoincTable" / "Loinc.csv").write_text(
        (FIXTURE / "Loinc.csv").read_text()
    )
    answers = tmp_path / "AccessoryFiles" / "AnswerFile"
    answers.mkdir(parents=True)
    for path in (FIXTURE / "AccessoryFiles" / "AnswerFile").glob("*.csv"):
        (answers / path.name).write_text(path.read_text())
    run(tmp_path)
    assert not (tmp_path / "Loinc.csv").exists()
    assert LoincTerm.objects.count() == 3
    assert LoincAnswerList.objects.count() > 0


# scenario: terminology-reference-data::loinc-release-read-from-the-zip
@pytest.mark.parametrize("prefix", ["", "Loinc_2.83/"])
def test_zip_gives_same_counts_as_folder(db, tmp_path, prefix):
    run(make_zip(tmp_path, prefix))
    zip_terms, zip_lists = LoincTerm.objects.count(), LoincAnswerList.objects.count()
    LoincTerm.objects.all().delete()
    LoincAnswerList.objects.all().delete()
    run(FIXTURE)
    assert zip_terms == LoincTerm.objects.count() == 3
    assert zip_lists == LoincAnswerList.objects.count()
    assert Source.objects.get(name="LOINC", version="TEST-1")


# scenario: terminology-reference-data::loinc-release-absent
def test_missing_zip_fails_cleanly(db, tmp_path):
    with pytest.raises(CommandError, match="data/vendor/loinc"):
        run(tmp_path / "nope.zip")
    assert Source.objects.count() == 0


# scenario: terminology-reference-data::unsafe-zip-member-aborts-the-import
@pytest.mark.parametrize("member", ["../x", "/abs/x", "a/../../x"])
def test_unsafe_zip_member_rejected(db, tmp_path, member):
    target = tmp_path / "bad.zip"
    with zipfile.ZipFile(target, "w") as archive:
        archive.write(FIXTURE / "Loinc.csv", "LoincTable/Loinc.csv")
        archive.writestr(member, "x")
    with pytest.raises(CommandError, match="unsafe member"):
        run(target)
    assert LoincTerm.objects.count() == 0
    assert Source.objects.count() == 0
    assert not (tmp_path / "x").exists()


# scenario: terminology-reference-data::unsafe-zip-member-aborts-the-import
def test_symlink_zip_member_rejected(db, tmp_path):
    target = tmp_path / "link.zip"
    with zipfile.ZipFile(target, "w") as archive:
        archive.write(FIXTURE / "Loinc.csv", "LoincTable/Loinc.csv")
        info = zipfile.ZipInfo("LoincTable/link")
        info.create_system = 3
        info.external_attr = 0o120777 << 16
        archive.writestr(info, "/etc/passwd")
    with pytest.raises(CommandError, match="link"):
        run(target)
    assert LoincTerm.objects.count() == 0


# scenario: terminology-reference-data::loinc-source-records-the-verified-licence-terms
def test_source_licence_verified_and_updated_on_rerun(db):
    run(FIXTURE, version="TEST-2")
    Source.objects.filter(name="LOINC", version="TEST-2").update(licence="old text")
    run(FIXTURE, version="TEST-2")
    source = Source.objects.get(name="LOINC", version="TEST-2")
    assert source.licence == SOURCE_LICENCE
    assert "5.8" in SOURCE_LICENCE
    assert Source.objects.filter(name="LOINC").count() == 1
