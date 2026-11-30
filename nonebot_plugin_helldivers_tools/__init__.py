from .image_builder import create_prompt

from nonebot import logger, on_command
from nonebot.adapters.onebot.v11 import MessageEvent, MessageSegment
from nonebot.params import ArgPlainText
from nonebot.plugin import PluginMetadata
from nonebot.typing import T_State

from .equipment import get_random_equipment, get_equipment_by_combination
from .utils import screen_shot

__plugin_meta__ = PluginMetadata(
    name="绝地潜兵小助手",
    description="绝地潜兵小助手,提供一些小功能，让超级地球更加美好！",
    usage="简报：获取星系战争简要概况\n"
          "随机战备：让机器人帮你随机一套战备",
    type="application",
    homepage="https://github.com/sansenhoshi/nonebot_plugin_helldivers_tools"
)

war_situation = on_command("简报")
random_helldivers = on_command("随机战备", block=True)


@war_situation.handle()
async def get_war_info(ev: MessageEvent):
    await war_situation.send("正在获取前线战况……\n本地化需要 30 秒左右，请民主地等待。")
    try:
        result = MessageSegment.image(await screen_shot())
    except Exception:
        logger.exception("地图截图失败")
        await war_situation.finish("暂时无法获取前线战况，请稍后重试。")
    await war_situation.finish(MessageSegment.reply(ev.message_id) + result)


TYPE_COMBINATIONS = {
    2: {'red': 2, 'blue': 1, 'green': 1},
    3: {'green': 2, 'red': 1, 'blue': 1},
    4: {'blue': 2, 'green': 1, 'red': 1},
    5: {'red': 3, 'blue': 1},
    6: {'green': 3, 'blue': 1},
    7: {'red': 2, 'blue': 2},
    8: {'blue': 2, 'green': 2},
    9: {'green': 2, 'red': 2},
    10: {'red': 4},
    11: {'green': 4}
}

PROMPT = MessageSegment.image(create_prompt(TYPE_COMBINATIONS))


@random_helldivers.got("pick_type", prompt=PROMPT)
async def got_random_helldivers(event: MessageEvent, state: T_State, pick_type: str = ArgPlainText()):
    logger.info(f"用户选择的战备类型: {pick_type}")
    choice = pick_type.strip()
    numeric = choice.isascii() and choice.isdecimal()
    if numeric:
        choice = choice.lstrip("0") or "0"
    if choice == "0":
        logger.info("用户选择退出随机战备")
        await random_helldivers.finish("已回归平民生活——")
    if choice not in {str(i) for i in range(1, 12)}:
        state["errors"] = state.get("errors", 0) + 1
        if state["errors"] >= 3:
            logger.info("持续输错退出随机战备")
            await random_helldivers.finish("已回归平民生活——")
        reason = "不在范围内" if numeric else "非数字"
        await random_helldivers.reject(f"您输入的 {pick_type} {reason}，请重新输入1到11，或者输入0退出")

    if int(choice) == 1:
        logger.info("用户选择纯随机战备")
        result = await get_random_equipment(4)  # 4 random equipments
    else:
        combination = TYPE_COMBINATIONS[int(choice)]
        logger.info(f"用户选择的战备组合: {combination}")
        result = await get_equipment_by_combination(combination)

    await random_helldivers.finish(
        MessageSegment.reply(event.message_id)
        + MessageSegment.text("您的随机结果是：\n")
        + MessageSegment.image(result.getvalue())
    )
