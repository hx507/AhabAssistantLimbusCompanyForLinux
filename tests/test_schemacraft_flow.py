from tasks.tools.schemacraft import SchemacraftFrame, SchemacraftRunner

ARROW_POS = (146, 82)
TUTORIAL_ARROW_POS = (190, 94)
ENTRY_POS = (884, 634)


class FakeFrame:
    def __init__(self, matches=None, *, lobby=False, top_text=""):
        self.matches = dict(matches or {})
        self.lobby = lobby
        self.top_text = top_text

    def find(self, name, *args, **kwargs):
        return self.matches.get(name)

    def is_lobby(self):
        return self.lobby

    def read_text(self, box):
        return self.top_text

    def blue_fraction(self, box):
        return 0.0

    def bottom_right_button_ready(self, box=None):
        return False


def test_overlay_tutorial_arrow_is_ignored_on_lobby_and_pack_pages():
    frame = FakeFrame({"tutorial_back_overlay_assets": ARROW_POS}, lobby=True)
    assert SchemacraftRunner.find_overlay_tutorial_back(frame) is None

    frame = FakeFrame(
        {
            "tutorial_back_overlay_assets": ARROW_POS,
            "sinner_packs_assets": (800, 130),
        }
    )
    assert SchemacraftRunner.find_overlay_tutorial_back(frame) is None

    frame = FakeFrame({"tutorial_back_overlay_assets": TUTORIAL_ARROW_POS})
    assert SchemacraftRunner.find_overlay_tutorial_back(frame) == TUTORIAL_ARROW_POS


def test_is_lobby_falls_back_to_pass_title_and_ocr():
    def make_frame(matches=None, text=""):
        return FakeFrame(matches, top_text=text)

    assert SchemacraftFrame.is_lobby(make_frame({"schemacraft_lv_assets": (2150, 112)}))
    assert SchemacraftFrame.is_lobby(make_frame({"schemacraft_pass_assets": (1916, 86)}))
    assert SchemacraftFrame.is_lobby(make_frame(text="图式构筑通行证 668/100 Lv34"))
    assert not SchemacraftFrame.is_lobby(make_frame())


def test_settlement_state_can_recover_from_drive_screen():
    runner = SchemacraftRunner()
    runner.settlement_confirmed = True
    frame = FakeFrame({"schemacraft_entry_assets": ENTRY_POS})
    assert runner.next_action(frame) == ("打开图式构筑", ENTRY_POS)
