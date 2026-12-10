"""Ein Fehler muss am Protokoll-Flag erkennbar sein, nicht nur am Wortlaut.

Bis 0.5.0 kamen fehlende API-Keys, OJP-Fehler und Transportfehler als
gewoehnliches Ergebnis zurueck (`isError: false`), mit dem Fehlertext in
`message` oder als Fliesstext. Ein Client, der nur das Flag liest — eine
Shell-Pipeline ueber mcpfs, eine Wiederholungsschleife —, las
`{"count": 0, "stops": [], "message": "Error: No OJP API key..."}` als
«keine Haltestellen». So gemessen am 10.12.2026 gegen das veroeffentlichte
Paket.

Die Positivkontrolle haelt die Grenze fest: «keine Haltestelle gefunden» ist
eine Auskunft und bleibt ein Ergebnis.

Geprueft ueber einen echten `Client`: nur dort ist `is_error` zu sehen.
"""

from __future__ import annotations

import httpx
import respx
from mcp import Client

from swiss_transport_mcp.api_client import OJP_V2_URL
from swiss_transport_mcp.ojp_client import OJP, SIRI
from swiss_transport_mcp.server import mcp

_EMPTY = f'<OJP xmlns="{OJP}" xmlns:siri="{SIRI}" version="2.0"></OJP>'


async def test_fehlender_ojp_key_kommt_als_fehler(monkeypatch) -> None:
    monkeypatch.delenv("TRANSPORT_API_KEY", raising=False)
    monkeypatch.delenv("TRANSPORT_OJP_API_KEY", raising=False)
    async with Client(mcp) as client:
        result = await client.call_tool("transport_search_stop", {"params": {"query": "Bern"}})

    assert result.is_error is True, "ein fehlender Key ist keine Auskunft ueber Haltestellen"
    assert "API key" in result.content[0].text


async def test_fehlender_erweiterungs_key_kommt_als_fehler(monkeypatch) -> None:
    monkeypatch.delenv("SIRI_SX_API_KEY", raising=False)
    async with Client(mcp) as client:
        result = await client.call_tool("get_transport_disruptions", {})

    assert result.is_error is True
    assert "SIRI_SX_API_KEY" in result.content[0].text


async def test_unbekanntes_evu_kommt_als_fehler(monkeypatch) -> None:
    monkeypatch.setenv("FORMATION_API_KEY", "k")
    async with Client(mcp) as client:
        result = await client.call_tool(
            "get_train_composition", {"train_number": "2806", "railway_company": "XYZ"}
        )

    assert result.is_error is True
    assert "Unbekanntes EVU" in result.content[0].text


@respx.mock
async def test_keine_haltestelle_bleibt_ergebnis(monkeypatch) -> None:
    monkeypatch.setenv("TRANSPORT_API_KEY", "k")
    respx.post(OJP_V2_URL).mock(return_value=httpx.Response(200, text=_EMPTY))
    async with Client(mcp) as client:
        result = await client.call_tool("transport_search_stop", {"params": {"query": "Nirgendwo"}})

    assert result.is_error is False, "«keine Haltestelle» ist eine Antwort, kein Fehler"
    assert result.structured_content["count"] == 0
