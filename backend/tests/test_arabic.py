"""Arabic normalisation tests (task 1.4)."""

from mansoub.arabic import normalize


def test_alef_forms_fold_to_bare_alef():
    assert normalize("أحمد إسلام آمن") == "احمد اسلام امن"


def test_taa_marbuta_folds_to_ha():
    assert normalize("الجامعة") == "الجامعه"


def test_alef_maqsura_folds_to_ya():
    assert normalize("مستشفى") == "مستشفي"


def test_tatweel_and_diacritics_stripped():
    assert normalize("الســلام") == "السلام"
    assert normalize("مُحَمَّد") == "محمد"


def test_latin_lowercased_and_spaces_collapsed():
    assert normalize("  AUC   Gate ") == "auc gate"


def test_spelling_variants_match():
    assert normalize("الجامعه الامريكيه") == normalize("الجامعة الأمريكية")
