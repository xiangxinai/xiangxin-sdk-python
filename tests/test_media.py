import json

import pytest
import respx

from xiangxin import AsyncXiangxinClient, Box, Noul, Span, SystemOneResponse, XiangxinClient, XiangxinError, asset
from .conftest import BASE


@respx.mock
def test_localization_and_noul(tmp_path):
    path = tmp_path / "photo.PNG"
    path.write_bytes(b"abc")
    answers = {
        "target": {"type": "box", "box": {"left": 0, "top": 0, "right": 1, "bottom": 1}, "confidence": 1},
        "names": {"type": "span", "spans": [
            {"path": "/text", "start": 1, "end": 3, "text": "张伟", "confidence": .9}
        ], "confidence": 1},
        "yes": {"type": "noul", "noul": .8, "confidence": .8, "probabilities": {"yes": .8, "no": .2}},
    }
    route = respx.post(BASE + "/v1/systemone").respond(200, json={"answers": answers})
    with XiangxinClient(api_key="test", base_url=BASE) as client:
        raw = client.with_raw_response.system_one(
            {"photo": "<pic>", "text": "😀张伟"},
            {"target": Box(instructions="红色矩形"), "names": Span(instructions="人名"), "yes": Noul(instructions="红色？")},
            assets={"<pic>": asset(path)},
        )
    body = json.loads(route.calls.last.request.content)
    assert body["questions"]["names"] == {"type": "span", "instructions": "人名"}
    assert body["assets"]["<pic>"] == {"type": "image", "format": "png", "data_base64": "YWJj"}
    result = raw.parse()
    assert result.boxes["target"].box.bottom == 1
    assert result.spans["names"].spans[0].text == "张伟"
    assert result.nouls["yes"].probabilities == {"yes": .8, "no": .2}
    assert result.nouls["yes"].confidence == .8
    assert result.model_dump()["answers"] == answers


@pytest.mark.asyncio
@respx.mock
async def test_async_media():
    route = respx.post(BASE + "/v1/systemone").respond(200, json={"answers": {"q": {"type": "noul", "noul": 1}}})
    assets = {"<a>": asset(b"a", "wav"), "<v>": asset(b"v", "mp4")}
    async with AsyncXiangxinClient(api_key="test", base_url=BASE) as client:
        result = await client.system_one(["<a>", "<v>"], {"q": Noul(instructions="匹配吗？")}, assets=assets)
    assert json.loads(route.calls.last.request.content)["assets"] == assets
    assert result.nouls["q"].confidence is None


def test_empty_spans_and_invalid_assets():
    result = SystemOneResponse(answers={"q": {"type": "span", "spans": [], "confidence": 0}})
    assert result.spans["q"].spans == []
    with pytest.raises(ValueError):
        asset(b"abc", "txt")
    with pytest.raises(ValueError):
        asset(b"", "jpg")
    with XiangxinClient(api_key="test", base_url=BASE) as client, pytest.raises(XiangxinError, match="only once"):
        client.system_one("state", {"q": Span(instructions="人名")}, assets={}, extra_body={"assets": {}})
