from module.automation import TextMatchResult, auto

# 弹窗标题约在 (0.50w, 0.48h)，取消/确认约在 (0.42w/0.61w, 0.69h)。
_DIALOG_CROP = (0.35, 0.42, 0.70, 0.76)
_CONFIRM_TARGETS = {
    "确认": "confirm",
    "Confirm": "confirm",
    "取消": "cancel",
    "Cancel": "cancel",
}


def click_confirm_dialog(template: str | None = None, take_screenshot: bool = False) -> bool:
    """点击通用确认弹窗的确认按钮（模板优先，失败后用窄区域 OCR 兜底）。

    多个旧确认模板（离开商店、放弃镜牢等）只覆盖旧 UI 位置，clam 搜索范围
    向外仅扩 30px，当前确认按钮可能完全落在范围外。这里统一用一次窄区域 OCR
    同时匹配确认/取消按钮，找不到取消按钮时按“确认在取消右侧 19.5% 屏宽”兜底。
    """
    if template and auto.click_element(template, take_screenshot=take_screenshot):
        return True
    if take_screenshot:
        if auto.ensure_screenshot() is None:
            return False
    elif auto.screenshot is None:
        if auto.take_screenshot() is None:
            return False
    width, height = auto.screenshot.size
    crop = (
        int(width * _DIALOG_CROP[0]),
        int(height * _DIALOG_CROP[1]),
        int(width * _DIALOG_CROP[2]),
        int(height * _DIALOG_CROP[3]),
    )
    result = auto.find_text_element(_CONFIRM_TARGETS, my_crop=crop)
    if not isinstance(result, TextMatchResult):
        return False
    x = result.position[0] + crop[0]
    y = result.position[1] + crop[1]
    if result.value == "confirm":
        auto.mouse_click(x, y)
    else:
        auto.mouse_click(x + int(width * 0.195), y)
    return True
