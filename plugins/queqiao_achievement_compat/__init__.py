"""Map QueQiao 0.6.1-beta.1 `achievement.translation` to `achievement.translate`."""

from typing import Any

from nonebot.plugin import PluginMetadata
from nonebot.adapters.minecraft import Adapter

__plugin_meta__ = PluginMetadata(
    name="queqiao_achievement_compat",
    description="Compatibility patch for QueQiao achievement translation payloads.",
    usage="Internal compatibility plugin; no commands.",
    type="library",
    supported_adapters={"~minecraft"},
)


def _coerce_translate(value: dict[str, Any]) -> dict[str, Any]:
    result = dict(value)
    args = result.get("args")
    if isinstance(args, list):
        coerced = []
        for item in args:
            if isinstance(item, dict):
                coerced.append(_coerce_translate(item))
            else:
                coerced.append({"text": str(item)})
        result["args"] = coerced
    return result


def _normalize_achievement(json_data: Any) -> Any:
    if not isinstance(json_data, dict):
        return json_data
    if json_data.get("post_type") != "notice":
        return json_data
    if json_data.get("event_name") != "PlayerAchievementEvent":
        return json_data

    achievement = json_data.get("achievement")
    if not isinstance(achievement, dict):
        return json_data

    translate = achievement.get("translate")
    if isinstance(translate, dict) and translate:
        return json_data

    new_achievement: dict[str, Any] | None = None

    translation = achievement.get("translation")
    if isinstance(translation, dict):
        new_achievement = dict(achievement)
        new_achievement["translate"] = _coerce_translate(translation)
    else:
        display = achievement.get("display")
        title = display.get("title") if isinstance(display, dict) else None
        if isinstance(title, dict) and title.get("text"):
            player = json_data.get("player")
            nickname = player.get("nickname", "") if isinstance(player, dict) else ""
            new_achievement = dict(achievement)
            new_achievement["translate"] = {
                "text": f"{nickname} 获得了成就[{title['text']}]"
            }

    if new_achievement is None:
        return json_data
    return {**json_data, "achievement": new_achievement}


if not getattr(Adapter, "_queqiao_achievement_compat_patched", False):
    _orig_json_to_event = Adapter.json_to_event.__func__

    def _json_to_event(cls, json_data: Any, self_id: str | None = None):
        return _orig_json_to_event(cls, _normalize_achievement(json_data), self_id)

    Adapter.json_to_event = classmethod(_json_to_event)
    Adapter._queqiao_achievement_compat_patched = True
