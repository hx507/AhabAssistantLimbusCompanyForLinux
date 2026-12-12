import sys
from math import ceil
from time import sleep

from module.automation import auto
from module.config import cfg
from module.decorator.decorator import begin_and_finish_time_log
from module.logger import log

WINDOWS_ORDERED_TEAM_PAGE_SWIPE_DISTANCE = 400
NAMED_TEAM_PAGE_SWIPE_DISTANCE = 385
TEAM_LIST_RESET_BOTTOM_MARGIN = 60
ORDERED_TEAM_PAGE_SIZE = 5
ORDERED_TEAM_COUNT = 40
ORDERED_TEAM_VISIBLE_ROWS = 6
ORDERED_TEAM_ROW_HEIGHT = 72.5
SIMULATOR_ORDERED_TEAM_PAGE_SWIPE_DISTANCE = 375
ORDERED_TEAM_LAST_PAGE_INDEX = (ORDERED_TEAM_COUNT - 1) // ORDERED_TEAM_PAGE_SIZE
ORDERED_TEAM_LAST_PAGE_START = ORDERED_TEAM_COUNT - ORDERED_TEAM_VISIBLE_ROWS + 1
ORDERED_TEAM_BOTTOM_PAGE_OFFSET = ORDERED_TEAM_ROW_HEIGHT / 2
ORDERED_TEAM_PAGE_SWIPE_DISTANCE = ORDERED_TEAM_ROW_HEIGHT * ORDERED_TEAM_PAGE_SIZE
ORDERED_TEAM_LAST_PAGE_SWIPE_DISTANCE = (
    (
        ORDERED_TEAM_LAST_PAGE_START
        - 1
        - (ORDERED_TEAM_LAST_PAGE_INDEX - 1) * ORDERED_TEAM_PAGE_SIZE
    )
    * ORDERED_TEAM_ROW_HEIGHT
    - ORDERED_TEAM_BOTTOM_PAGE_OFFSET
)


def _reset_dialog_visible() -> bool:
    """判断「要重置编队顺序吗？」确认框是否仍在屏幕上。

    旧版 clear_selection_confirm 模板在游戏 UI 更新后相似度会掉到 0.2 左右，
    只看模板会把已经打开的确认框当成没有弹窗，后续编队点击就会先被弹窗吃掉。
    这里用弹窗标题做 OCR 兜底，并限制在中央区域，避免命中右下角的重置按钮。
    """
    if auto.screenshot is None:
        return False
    width, height = auto.screenshot.size
    crop = (int(width * 0.20), int(height * 0.20), int(width * 0.80), int(height * 0.80))
    return bool(
        auto.find_language_text(["要重置", "重置该编队"], ["Reset this", "reset this"], my_crop=crop)
    )


def _reset_confirm_position():
    """按旧模板中确认按钮的相对位置计算当前分辨率下的点击坐标。"""
    from utils.image_utils import ImageUtils

    template = ImageUtils.load_image("teams/clear_selection_confirm_assets.png", resize=False)
    if template is None or auto.screenshot is None:
        return None
    bbox = ImageUtils.get_bbox(template)
    template_height, template_width = template.shape[:2]
    width, height = auto.screenshot.size
    return (
        (bbox[0] + bbox[2]) / 2 * width / template_width,
        (bbox[1] + bbox[3]) / 2 * height / template_height,
    )


def _selected_sinner_positions():
    """返回当前编队页上所有「SELECTED」标记的中心坐标。"""
    return auto.find_element("teams/selected.png", find_type="image_with_multiple_targets", threshold=0.8) or []


def _selected_sinner_indices(first_sinner, scale) -> set[int]:
    """把 SELECTED 标记映射回罪人位置（0-11）。

    标记位于卡牌内部，x 对应 6 列，y 对应 2 行；取最近的卡牌中心即可。
    """
    col_gap = 270 * scale
    row_gap = 500 * scale
    indices = set()
    for x, y in _selected_sinner_positions():
        col = max(0, min(5, round((x - first_sinner[0]) / col_gap)))
        row = 0 if abs(y - first_sinner[1]) < abs(y - (first_sinner[1] + row_gap)) else 1
        indices.add(row * 6 + col)
    return indices


def _click_reset_confirm(dialog_visible: bool = False) -> bool:
    """点击重置编队确认框的确认按钮，模板失效时使用相对位置兜底。"""
    if auto.click_element("teams/clear_selection_confirm_assets.png"):
        return True
    if not dialog_visible and not _reset_dialog_visible():
        return False
    expected = _reset_confirm_position()
    if expected is None:
        return False
    # 模板虽然低于正常阈值，但仍可能落在确认按钮附近；用低阈值结果微调点击位置。
    position = expected
    if auto.screenshot is not None:
        low = auto.find_element("teams/clear_selection_confirm_assets.png", threshold=0.15)
        tolerance = auto.screenshot.size[0] * 0.03
        if low and abs(low[0] - expected[0]) <= tolerance and abs(low[1] - expected[1]) <= tolerance:
            position = low
    log.debug(f"确认框模板未命中，点击确认按钮: {position}")
    auto.mouse_click(position[0], position[1])
    return True


# 清队
def clean_team():
    scale = cfg.set_win_size / 1440
    # 编队页刚出现时还在播入场动画，立即点重置可能被吞掉或延迟几秒才弹确认框。
    sleep(1.5)
    for attempt in range(4):
        # 自动截图
        if auto.take_screenshot() is None:
            continue
        if _reset_dialog_visible():
            if not _click_reset_confirm(dialog_visible=True):
                return
            sleep(1.2)
            continue
        if attempt > 0 and not _selected_sinner_positions():
            return
        if not (identify_position := auto.find_element("teams/identify_assets.png")):
            return
        auto.mouse_action_with_pos([identify_position[0], identify_position[1] + 600 * scale])
        # 确认框可能在点击后延迟数秒才出现，必须等到它真正出现再确认，
        # 否则后面的编队点击会先被弹窗吃掉，导致漏选。
        dialog_seen = False
        for _ in range(6):
            sleep(0.6)
            if auto.take_screenshot() is None:
                continue
            if _reset_dialog_visible():
                dialog_seen = True
                break
        if dialog_seen:
            if not _click_reset_confirm(dialog_visible=True):
                return
            sleep(1.2)
        else:
            # 没有确认框时也可能已经直接清空，留出界面刷新时间再校验。
            sleep(0.8)
    if auto.take_screenshot() is not None and _selected_sinner_positions():
        log.warning("清空编队后仍有已选罪人，继续编队")


@begin_and_finish_time_log(task_name="罪人编队")
# 编队
def team_formation(sinner_team):
    scale = cfg.set_win_size / 1440
    # sinner_team 的索引是罪人位置，值是该罪人的出战顺序（0 表示未选）。
    # 按顺序排序后逐一点击；即使配置里的顺序值出现空洞或重复，也不会像
    # 原来那样在第一个缺失序号处直接 return，导致后面已选罪人全部漏选。
    ordered_sinners = sorted(
        (int(order), sinner) for sinner, order in enumerate(sinner_team) if int(order) > 0
    )
    if not ordered_sinners:
        log.warning("未选择任何罪人，跳过编队")
        return
    expected = {sinner for _, sinner in ordered_sinners if 0 <= sinner < 12}
    log.debug(f"编队点击顺序: {ordered_sinners}")

    # 最多整队重来一次：清队/编队过程中任何一次点击被弹窗或动画吞掉，
    # 最终 SELECTED 集合都会和配置不一致，此时重新清队再选一遍。
    for attempt in range(2):
        clean_team()
        while auto.take_screenshot() is None:
            continue
        if reset_team := auto.find_element("teams/identify_assets.png"):
            first_sinner = [reset_team[0] - 1800 * scale, reset_team[1] + 130 * scale]
        else:
            log.error("无法找到罪人编队的起始位置")
            return
        sleep(0.8)

        for order, sinner in ordered_sinners:
            if not 0 <= sinner < 12:
                log.warning(f"跳过非法罪人位置: 顺序={order}, 位置={sinner}")
                continue
            if sinner <= 5:
                auto.mouse_click(first_sinner[0] + 270 * sinner * scale, first_sinner[1])
            else:
                auto.mouse_click(
                    first_sinner[0] + 270 * (sinner - 6) * scale,
                    first_sinner[1] + 500 * scale,
                )
            sleep(cfg.mouse_action_interval)

        sleep(0.5)
        if auto.take_screenshot() is None:
            return
        if _reset_dialog_visible():
            log.warning("编队过程中出现重置确认框，重新清队编队")
            continue
        selected = _selected_sinner_indices(first_sinner, scale)
        if selected == expected:
            log.debug(f"编队校验通过: {sorted(expected)}")
            return
        log.warning(
            f"编队校验失败: 期望 {sorted(expected)}, 实际 {sorted(selected)}，重新编队"
        )
    log.error("编队校验重试后仍不一致，请检查编队配置")


def _ordered_team_page_swipe_distance(page_index=None):
    if not cfg.simulator:
        return WINDOWS_ORDERED_TEAM_PAGE_SWIPE_DISTANCE
    if getattr(cfg, "simulator_type", 10) == 0:
        if page_index == ORDERED_TEAM_LAST_PAGE_INDEX:
            return ORDERED_TEAM_LAST_PAGE_SWIPE_DISTANCE
        return ORDERED_TEAM_PAGE_SWIPE_DISTANCE
    return SIMULATOR_ORDERED_TEAM_PAGE_SWIPE_DISTANCE


def _team_list_reset_swipe_distance(start_y, window_height, scale):
    """Return a downward reset distance whose endpoint stays inside the client."""
    return max(0, window_height - start_y - TEAM_LIST_RESET_BOTTOM_MARGIN * scale)


def _team_list_reset_swipe_count(reset_distance, scale):
    """Return enough reset swipes to cover all 40 rows from the bottom."""
    scroll_extent = (
        (ORDERED_TEAM_LAST_PAGE_START - 1) * ORDERED_TEAM_ROW_HEIGHT
        - ORDERED_TEAM_BOTTOM_PAGE_OFFSET
    ) * scale
    return ceil(scroll_extent / max(reset_distance, 1))


def _ordered_team_location(num):
    page_count = (num - 1) // ORDERED_TEAM_PAGE_SIZE
    logical_page_start = page_count * ORDERED_TEAM_PAGE_SIZE + 1
    visible_page_start = min(logical_page_start, ORDERED_TEAM_LAST_PAGE_START)
    return page_count, num - visible_page_start


def _ordered_team_click_offset(page_count, team_order):
    offset = ORDERED_TEAM_ROW_HEIGHT * team_order
    if page_count == ORDERED_TEAM_LAST_PAGE_INDEX:
        offset += ORDERED_TEAM_BOTTOM_PAGE_OFFSET
    return offset


@begin_and_finish_time_log(task_name="寻找队伍")
# 找队
def select_battle_team(num):
    scale = cfg.set_win_size / 1440
    my_position = [0, 150 * scale]
    find = False
    while auto.take_screenshot() is None:
        continue
    if auto.find_element("home/first_prompt_assets.png", model="clam", threshold=0.9):
        if back_button := auto.find_element("home/back_assets.png", model="normal"):
            auto.mouse_click(back_button[0], back_button[1])
        elif back_button := auto.find_element("home/back2_assets.png", model="normal"):
            auto.mouse_click(back_button[0], back_button[1])
    if identify_position := auto.find_element("teams/identify_assets.png", take_screenshot=True):
        position = [identify_position[0] - 2150 * scale, identify_position[1] + 215 * scale]
        auto.mouse_click(1, 1)
        my_position[0] += position[0]
        my_position[1] += position[1]
        auto.mouse_click(my_position[0], my_position[1])
        sleep(0.5)
        reset_distance = _team_list_reset_swipe_distance(
            my_position[1], cfg.set_win_size, scale
        )
        reset_swipe_count = _team_list_reset_swipe_count(reset_distance, scale)
        for _ in range(reset_swipe_count):
            auto.mouse_swipe_for_team_scroll(
                my_position[0], my_position[1], dy=reset_distance, duration=0.3
            )
        sleep(0.75)
        first_position = [position[0], position[1] + 70 * scale]
        if cfg.select_team_by_order:
            team_range, team_order = _ordered_team_location(num)
            for page_index in range(1, team_range + 1):
                ordered_page_distance = _ordered_team_page_swipe_distance(page_index)
                auto.mouse_swipe_for_team_scroll(
                    first_position[0],
                    first_position[1] + 375 * scale,
                    dy=-ordered_page_distance * scale,
                    duration=0.3,
                )
                sleep(1)
            auto.mouse_click(
                first_position[0],
                first_position[1]
                + _ordered_team_click_offset(team_range, team_order) * scale,
            )
            log.info(f"成功找到队伍 # {num}")
            sleep(1)
            return True
        else:
            team_name_zh = ["编队#" + str(num), "#" + str(num)]
            team_name_en = [f"TEAMS #{num}", f"TEAMS#{num}", f"TFAMS#{num}", f"#{num}"]
            position_bbox = (0, 0, position[0] + 130 * scale, position[1] + 600 * scale)
            if sys.platform.startswith("linux"):
                # gamescope 下拖拽滚动容易丢事件；鼠标滚轮在这个列表上更稳定。
                scroll_x = position[0] + 100 * scale
                scroll_y = position[1] + 300 * scale
                auto.mouse_scroll_at(scroll_x, scroll_y, direction=20)
                sleep(1)
                for _ in range(24):
                    while auto.take_screenshot() is None:
                        continue
                    if team_position := auto.find_language_text(
                        team_name_zh, team_name_en, my_crop=position_bbox
                    ):
                        auto.mouse_action_with_pos(team_position, offset=False)
                        find = True
                        break
                    auto.mouse_scroll_at(scroll_x, scroll_y, direction=-2)
                    sleep(0.6)
            else:
                for _ in range(10):
                    while auto.take_screenshot() is None:
                        continue
                    if team_position := auto.find_language_text(
                        team_name_zh, team_name_en, my_crop=position_bbox
                    ):
                        auto.mouse_action_with_pos(team_position, offset=False)
                        find = True
                        break
                    auto.mouse_swipe_for_team_scroll(
                        first_position[0],
                        first_position[1] + 375 * scale,
                        dy=-NAMED_TEAM_PAGE_SWIPE_DISTANCE * scale,
                        duration=0.3,
                    )
                    sleep(1)
                    while auto.take_screenshot() is None:
                        continue
            if find:
                msg = f"成功找到队伍 # {num}"
                log.info(msg)
                sleep(1)
                return True
            else:
                msg = f"找不到队伍 # {num}"
                log.info(msg)
                return False


def deal_with_spills():
    import cv2
    import numpy as np

    from module.ocr import ocr
    from utils.image_utils import ImageUtils

    scale = cfg.set_win_size / 1440
    sinner_nums_bbox = ImageUtils.get_bbox(ImageUtils.load_image("battle/normal_to_battle_assets.png"))
    sinner_nums_bbox = (
        sinner_nums_bbox[0],
        sinner_nums_bbox[1] - 115 * scale,
        sinner_nums_bbox[2],
        sinner_nums_bbox[3] - 115 * scale,
    )
    sc = ImageUtils.crop(np.array(auto.screenshot), sinner_nums_bbox)
    sc = cv2.bitwise_not(sc)
    mask = cv2.inRange(sc, 220, 255)
    mask = cv2.bitwise_not(mask)
    background = np.zeros((300, 300), dtype=np.uint8)
    h, w = mask.shape[:2]
    y_off = (300 - h) // 2
    x_off = (300 - w) // 2
    background[y_off : y_off + h, x_off : x_off + w] = mask
    try:
        result = ocr.run(background)
        ocr_result = [result.txts[i] for i in range(len(result.txts))]
        ocr_result = "".join(ocr_result)
        log.debug(f"对于配队人数OCR得到：{ocr_result}")
        if "/" in ocr_result:
            result = ocr_result.split("/")
            result = [i.strip() for i in result]
            import re

            now = int(re.sub(r"\D", "", result[-2]))
            max = int(re.sub(r"\D", "", result[-1]))
            if now > max:
                all_selected = auto.find_element("teams/selected.png", find_type="image_with_multiple_targets")
                kernel = np.ones((3, 3), np.uint8)
                for selected in all_selected:
                    try:
                        order_bbox = (
                            selected[0] - 40 * scale,
                            selected[1] - 120 * scale,
                            selected[0] + 40 * scale,
                            selected[1] - 30 * scale,
                        )
                        sc2 = ImageUtils.crop(np.array(auto.screenshot), order_bbox)
                        background2 = np.zeros((300, 300), dtype=np.uint8)
                        h, w = sc2.shape[:2]
                        y_off = (300 - h) // 2
                        x_off = (300 - w) // 2
                        background2[y_off : y_off + h, x_off : x_off + w] = sc2
                        result = ocr.run(background2)
                        ocr_result = [result.txts[i] for i in range(len(result.txts))]
                        ocr_result = "".join(ocr_result)
                        if ocr_result == "G":
                            ocr_result = "6"
                        if int(ocr_result) == 1:
                            # 再腐蚀 3 次
                            background2 = cv2.erode(background2, kernel, iterations=3)
                            # 再膨胀 2 次
                            background2 = cv2.dilate(background2, kernel, iterations=2)
                            result = ocr.run(background2)
                            ocr_result = [result.txts[i] for i in range(len(result.txts))]
                            ocr_result = "".join(ocr_result)
                        if int(ocr_result) > max:
                            auto.mouse_click(selected[0], selected[1])
                    except Exception:
                        continue
    except Exception:
        pass


@begin_and_finish_time_log(task_name="检查队伍剩余战斗力")
def check_team():
    # 至少还有5人可以战斗
    sinner_nums = [f"{a}/{b}" for b in range(5, 10) for a in range(5, b + 1)]
    if auto.find_element(sinner_nums, find_type="text"):
        return True
    else:
        return False


@begin_and_finish_time_log(task_name="加载编队码")
def load_team_code_in_game(team_code: str) -> bool:
    """在游戏中加载编队码

    Args:
        team_code: 编队码字符串

    Returns:
        成功返回 True，失败返回 False
    """
    # 验证当前在队伍选择界面
    if not auto.find_element("mirror/road_to_mir/select_team_confirm_assets.png"):
        log.warning("未在队伍选择界面，跳过编队码加载")
        return False

    # 最多重试3次
    max_retries = 3
    for _ in range(1, max_retries + 1):
        # 截图
        while auto.take_screenshot() is None:
            continue

        # 点击队伍代码按钮
        auto.click_element("teams/team_code_assets.png")
        sleep(1)

        # 查找并点击加载编队码按钮
        auto.click_element("teams/load_team_code_button_assets.png", take_screenshot=True)
        sleep(1)

        # 查找根据取消按钮判断输入框是否出现
        if not auto.find_element("teams/team_code_cancel_button_assets.png", take_screenshot=True):
            # 尝试点击取消按钮返回
            auto.mouse_click_blank()
            sleep(1)
            continue

        # 使用 input_text(text) 直接输入编队码
        auto.input_text(team_code)
        sleep(0.5)  # 等待输入完成

        # 点击确认按钮，最多重试 3 次
        for _ in range(3):
            if auto.click_element("teams/team_code_confirm_button_assets.png", take_screenshot=True):
                sleep(1)
            else:
                break

        # 验证返回队伍选择界面
        if auto.find_element("teams/team_code_assets.png", take_screenshot=True):
            return True
        else:
            auto.click_element("teams/team_code_cancel_button_assets.png")
            sleep(1)

    auto.mouse_click(100, 100)  # 点击左上角关闭
    log.warning(f"加载编队码失败，已重试{max_retries}次: {team_code}")
    return False
