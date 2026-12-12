"""The built-in styles: every file and setting a style needs, in one table."""

import pytest
from fontTools.ttLib import TTFont

from mengshen.config import FontType, NameID, style_named, style_of
from mengshen.config.styles import STYLE_NAMES, STYLES
from mengshen.scripts.retrieve_latin_alphabet import ALPHABET, REQUIRED_ALPHABET


def test_the_built_in_styles_in_build_order():
    assert STYLE_NAMES == ("serif", "handwritten", "sans")
    assert [style.font_type for style in STYLES.values()] == [
        FontType.SERIF,
        FontType.HANDWRITTEN,
        FontType.SANS,
    ]


@pytest.mark.parametrize(
    ("name", "base", "letters", "output"),
    [
        (
            "serif",
            "SourceHanSerifCN-Regular.ttf",
            "mplus-1m-medium.ttf",
            "Mengshen-Serif.ttf",
        ),
        (
            "handwritten",
            "XiaolaiMonoSC-without-Hangul-Regular.ttf",
            "latin-alphabet-of-SetoFont-SP.ttf",
            "Mengshen-Handwritten.ttf",
        ),
        (
            "sans",
            "SarasaGothicSC-Regular.ttf",
            "latin-alphabet-of-SarasaMonoSC-Regular.ttf",
            "Mengshen-Sans.ttf",
        ),
    ],
)
def test_a_style_names_its_fonts_and_its_output(name, base, letters, output):
    style = style_named(name)

    assert style.name == name
    assert style.base_font.name == base
    assert style.alphabet_font.name == letters
    assert style.output_file == output


@pytest.mark.parametrize("name", STYLE_NAMES)
def test_the_fonts_of_every_style_are_in_the_repository(name):
    style = style_named(name)

    assert style.base_font.is_file()
    assert style.alphabet_font.is_file()


@pytest.mark.parametrize("name", STYLE_NAMES)
def test_the_output_file_is_named_after_the_english_full_name(name):
    style = style_named(name)
    english_full_names = {
        entry["nameString"]
        for entry in style.name_table
        if entry["nameID"] == NameID.FULL_NAME and entry["languageID"] in (0, 1033)
    }

    assert {name.replace(" ", "-") for name in english_full_names} == {
        style.output_file.removesuffix(".ttf")
    }


@pytest.mark.parametrize("name", ["custom", "han_serif", "HanSerif", ""])
def test_a_name_that_is_not_a_built_in_style_is_an_error(name):
    with pytest.raises(ValueError, match="serif, handwritten"):
        style_named(name)


def test_a_custom_font_has_no_built_in_style():
    with pytest.raises(ValueError, match="Unsupported font type"):
        style_of(FontType.CUSTOM)


@pytest.mark.parametrize("name", STYLE_NAMES)
def test_a_style_found_by_type_is_the_one_found_by_name(name):
    style = style_named(name)

    assert style_of(style.font_type) is style


def letter_glyphs(name: str) -> tuple[TTFont, dict[str, str]]:
    """The letter font of a style and the glyph of each pinyin letter it has."""
    font = TTFont(style_named(name).alphabet_font)
    cmap = font.getBestCmap() or {}
    return font, {
        letter: cmap[ord(letter)] for letter in ALPHABET if ord(letter) in cmap
    }


@pytest.mark.parametrize("name", STYLE_NAMES)
def test_the_pinyin_letters_of_a_style_are_fixed_width(name):
    """The pinyin is laid out with one width for every letter.

    A style whose letters differ in width gets gaps after i and l and an m
    that runs into the next letter (docs/spec/FONT_SPEC.md).
    """
    font, glyphs = letter_glyphs(name)
    widths = {font["hmtx"][glyph][0] for glyph in glyphs.values()}

    assert len(glyphs) >= len(REQUIRED_ALPHABET)
    assert len(widths) == 1, sorted(widths)


@pytest.mark.parametrize("name", STYLE_NAMES)
def test_the_pinyin_letters_of_a_style_are_drawn_without_components(name):
    """A letter made of components loses them in the built font.

    The letter is copied into the base font by its outline; a component it
    refers to (the stem of í, the mark of é) is not copied with it.
    """
    font, glyphs = letter_glyphs(name)

    assert [
        letter for letter, glyph in glyphs.items() if font["glyf"][glyph].isComposite()
    ] == []
