"""Tests for the CUR Gás Natural API client.

The OAuth2 authorization-code + PKCE handshake is the fragile part of this
integration, so these tests pin down the whole chain — including the failure
modes seen live (``?error=bad_credentials``, a stale bearer token).
"""

from datetime import date
import re

import aiohttp
from aioresponses import aioresponses
import pytest

from custom_components.curgasnatural.api import (
    CurGasNaturalAuthError,
    CurGasNaturalClient,
    CurGasNaturalConnectionError,
    CurGasNaturalError,
    CurGasNaturalReadingRejected,
)
from custom_components.curgasnatural.const import (
    AUTH_BASE_URL,
    CSRF_PATH,
    LOGIN_PATH,
    OAUTH_REDIRECT_URI,
    OCC_BASE_SITE,
    OCC_BASE_URL,
    TOKEN_PATH,
)

AUTHORIZE_URL = re.compile(
    r"^https://api-portal\.curgasnatural\.pt/authorizationserver/oauth/authorize\?.*"
)
CSRF_URL = f"{AUTH_BASE_URL}{CSRF_PATH}"
LOGIN_URL = f"{AUTH_BASE_URL}{LOGIN_PATH}"
TOKEN_URL = f"{AUTH_BASE_URL}{TOKEN_PATH}"
OCC_ROOT = f"{OCC_BASE_URL}/occ/v2/{OCC_BASE_SITE}"
CLIENT_INFO_URL = re.compile(
    re.escape(f"{OCC_ROOT}/users/current/selfcare/clientInfo") + r"\?.*"
)
CONTRACT_INFO_URL = re.compile(
    re.escape(f"{OCC_ROOT}/users/current/selfcare/selfCareContractInfo") + r"\?.*"
)

CODE_REDIRECT = f"{OAUTH_REDIRECT_URI}?code=test-code&state=test-state"
TOKEN_RESPONSE = {
    "access_token": "access-1",
    "refresh_token": "refresh-1",
    "scope": "basic",
    "token_type": "Bearer",
    "expires_in": 43199,
}
CLIENT_INFO_RESPONSE = {
    "customerPk": "0000000000000",
    "email": "user@example.pt",
    "firstName": "Test",
    "lastName": "User",
    "associatedContracts": [
        {
            "guid": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
            "contractNumber": "34_00000000_00000000",
            "energyType": "GAS",
            "name": "R. EXAMPLE   1, 2, 3",
        }
    ],
}


def mock_successful_login(mocked: aioresponses, *, token=None) -> None:
    """Register the four responses a successful login walks through."""
    mocked.get(AUTHORIZE_URL, status=302, headers={"Location": OAUTH_REDIRECT_URI})
    mocked.get(CSRF_URL, payload={"parameterName": "_csrf", "token": "csrf-1"})
    mocked.post(LOGIN_URL, status=302, headers={"Location": CODE_REDIRECT})
    mocked.post(TOKEN_URL, payload=token or TOKEN_RESPONSE)


async def test_login_completes_the_pkce_flow():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        await client.async_login()
    await client.close()


async def test_login_sends_the_code_verifier_on_the_token_exchange():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        await client.async_login()

        token_calls = [
            call
            for key, calls in mocked.requests.items()
            for call in calls
            if str(key[1]).endswith(TOKEN_PATH)
        ]
        body = token_calls[0].kwargs["data"]

    assert body["grant_type"] == "authorization_code"
    assert body["code"] == "test-code"
    # PKCE: a public client proves possession with the verifier, not a secret.
    assert body["code_verifier"]
    assert "client_secret" not in body
    await client.close()


async def test_bad_credentials_raise_auth_error():
    client = CurGasNaturalClient("user@example.pt", "wrong")
    with aioresponses() as mocked:
        mocked.get(AUTHORIZE_URL, status=302, headers={"Location": OAUTH_REDIRECT_URI})
        mocked.get(CSRF_URL, payload={"parameterName": "_csrf", "token": "csrf-1"})
        mocked.post(
            LOGIN_URL,
            status=302,
            headers={"Location": f"{OAUTH_REDIRECT_URI}?error=bad_credentials"},
        )

        with pytest.raises(CurGasNaturalAuthError, match="bad_credentials"):
            await client.async_login()
    await client.close()


async def test_login_without_a_code_raises_auth_error():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mocked.get(AUTHORIZE_URL, status=302, headers={"Location": OAUTH_REDIRECT_URI})
        mocked.get(CSRF_URL, payload={"parameterName": "_csrf", "token": "csrf-1"})
        # A 302 chain that never produces a code (e.g. bounced back to login).
        mocked.post(LOGIN_URL, status=302, headers={"Location": ""})

        with pytest.raises(CurGasNaturalAuthError, match="authorization code"):
            await client.async_login()
    await client.close()


async def test_authorize_step_failure_raises_auth_error():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mocked.get(AUTHORIZE_URL, status=400, body="no OAuth client")

        with pytest.raises(CurGasNaturalAuthError, match="HTTP 400"):
            await client.async_login()
    await client.close()


async def test_missing_csrf_token_raises_auth_error():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mocked.get(AUTHORIZE_URL, status=302, headers={"Location": OAUTH_REDIRECT_URI})
        mocked.get(CSRF_URL, payload={"error": "bad_request"})

        with pytest.raises(CurGasNaturalAuthError, match="CSRF"):
            await client.async_login()
    await client.close()


async def test_a_token_response_without_access_token_is_not_quoted():
    """The message reaches the log, so it must not carry what the portal sent."""
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mocked.post(TOKEN_URL, payload={"refresh_token": "refresh-secret"})

        with pytest.raises(CurGasNaturalAuthError, match="No access token") as err:
            await client._exchange_code("code-1", "verifier-1")

    assert "refresh-secret" not in str(err.value)
    await client.close()


async def test_connection_failure_raises_connection_error():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mocked.get(AUTHORIZE_URL, exception=aiohttp.ClientError("network down"))

        with pytest.raises(CurGasNaturalConnectionError):
            await client.async_login()
    await client.close()


async def test_a_timeout_raises_connection_error():
    """A timeout is not an ``aiohttp.ClientError``, so it needs its own handling."""
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mocked.get(AUTHORIZE_URL, exception=TimeoutError)

        with pytest.raises(CurGasNaturalConnectionError):
            await client.async_login()
    await client.close()


async def test_a_timeout_mid_poll_raises_connection_error():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.get(CLIENT_INFO_URL, exception=TimeoutError)

        with pytest.raises(CurGasNaturalConnectionError):
            await client.async_list_contracts()
    await client.close()


async def test_list_contracts_returns_the_associated_contracts():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.get(CLIENT_INFO_URL, payload=CLIENT_INFO_RESPONSE)

        contracts = await client.async_list_contracts()

    assert len(contracts) == 1
    assert contracts[0]["contractNumber"] == "34_00000000_00000000"
    await client.close()


async def test_list_contracts_sends_the_bearer_token():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.get(CLIENT_INFO_URL, payload=CLIENT_INFO_RESPONSE)
        await client.async_list_contracts()

        occ_calls = [
            call
            for key, calls in mocked.requests.items()
            for call in calls
            if "clientInfo" in str(key[1])
        ]

    assert occ_calls[0].kwargs["headers"]["Authorization"] == "Bearer access-1"
    await client.close()


async def test_list_contracts_tolerates_a_payload_without_contracts():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.get(CLIENT_INFO_URL, payload={"email": "user@example.pt"})

        assert await client.async_list_contracts() == []
    await client.close()


async def test_a_valid_token_is_reused_instead_of_logging_in_again():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.get(CLIENT_INFO_URL, payload=CLIENT_INFO_RESPONSE)
        mocked.get(CLIENT_INFO_URL, payload=CLIENT_INFO_RESPONSE)

        await client.async_list_contracts()
        await client.async_list_contracts()

        logins = [
            call
            for key, calls in mocked.requests.items()
            for call in calls
            if str(key[1]).endswith(LOGIN_PATH)
        ]

    assert len(logins) == 1
    await client.close()


async def test_an_expired_token_is_renewed_with_the_refresh_grant():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.get(CLIENT_INFO_URL, payload=CLIENT_INFO_RESPONSE)
        await client.async_list_contracts()

        # Force the cached token past its deadline.
        client._expires_at = 0.0
        mocked.post(
            TOKEN_URL,
            payload={**TOKEN_RESPONSE, "access_token": "access-2"},
        )
        mocked.get(CLIENT_INFO_URL, payload=CLIENT_INFO_RESPONSE)
        await client.async_list_contracts()

        refreshes = [
            call
            for key, calls in mocked.requests.items()
            for call in calls
            if str(key[1]).endswith(TOKEN_PATH)
        ]
        logins = [
            call
            for key, calls in mocked.requests.items()
            for call in calls
            if str(key[1]).endswith(LOGIN_PATH)
        ]

    assert refreshes[-1].kwargs["data"]["grant_type"] == "refresh_token"
    # A refresh must not fall back to the full four-request dance.
    assert len(logins) == 1
    await client.close()


async def test_a_rejected_token_triggers_exactly_one_re_login():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.get(CLIENT_INFO_URL, status=401)
        mock_successful_login(mocked)
        mocked.get(CLIENT_INFO_URL, payload=CLIENT_INFO_RESPONSE)

        contracts = await client.async_list_contracts()

        logins = [
            call
            for key, calls in mocked.requests.items()
            for call in calls
            if str(key[1]).endswith(LOGIN_PATH)
        ]

    assert len(contracts) == 1
    assert len(logins) == 2
    await client.close()


async def test_a_persistently_rejected_token_gives_up():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.get(CLIENT_INFO_URL, status=401)
        mock_successful_login(mocked)
        mocked.get(CLIENT_INFO_URL, status=401)

        with pytest.raises(CurGasNaturalAuthError):
            await client.async_list_contracts()
    await client.close()


async def test_get_data_requests_the_expected_reading_window():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        for path in (
            "selfCareContractInfo",
            "getMeterRead",
            "getLastMeterRead",
            "invoices/last-invoice",
            "invoices",
        ):
            mocked.post(
                re.compile(
                    re.escape(f"{OCC_ROOT}/users/current/selfcare/")
                    + rf".*{re.escape(path)}\?.*"
                ),
                payload={},
            )

        raw = await client.async_get_data(
            "contract-1", today=date(2026, 7, 31), cui=None
        )

        reads = [
            call
            for key, calls in mocked.requests.items()
            for call in calls
            if "getMeterRead" in str(key[1])
        ]
        body = reads[0].kwargs["json"]

    # HISTORY_DAYS = 400 days back from the supplied "today".
    assert body["dateTo"] == "20260731"
    assert body["dateFrom"] == "20250626"
    assert body["energyType"] == "GAS"
    assert body["contractId"] == "contract-1"
    assert "contract" in raw
    await client.close()


async def test_get_data_skips_the_distributor_lookup_without_a_cui():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.post(
            re.compile(re.escape(f"{OCC_ROOT}/users/current/selfcare/") + r".*"),
            payload={},
            repeat=True,
        )

        raw = await client.async_get_data(
            "contract-1", today=date(2026, 7, 31), cui=None
        )

    assert "distributor" not in raw
    await client.close()


async def test_get_contract_info_returns_a_dict_even_on_a_odd_payload():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.post(CONTRACT_INFO_URL, payload=["unexpected"])

        assert await client.async_get_contract_info("contract-1") == {}
    await client.close()


async def test_a_portal_outage_is_a_connection_error_not_an_auth_failure():
    """A 5xx must not make Home Assistant ask for a password that was never wrong.

    ConfigEntryAuthFailed unloads the entry and prompts for reauth with no retry,
    while ConfigEntryNotReady retries with backoff. Classifying a maintenance
    window as an auth failure therefore leaves the integration dead until someone
    retypes their credentials by hand.
    """
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mocked.get(AUTHORIZE_URL, status=503, body="<html>maintenance</html>")

        with pytest.raises(CurGasNaturalConnectionError, match="503"):
            await client.async_login()
    await client.close()


async def test_a_4xx_on_authorize_is_still_an_auth_failure():
    """The live 400 "No OAuth client related to request" must keep its meaning."""
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mocked.get(AUTHORIZE_URL, status=400, body="no OAuth client")

        with pytest.raises(CurGasNaturalAuthError, match="HTTP 400"):
            await client.async_login()
    await client.close()


async def test_a_5xx_from_the_token_endpoint_is_a_connection_error():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mocked.get(AUTHORIZE_URL, status=302, headers={"Location": OAUTH_REDIRECT_URI})
        mocked.get(CSRF_URL, payload={"parameterName": "_csrf", "token": "csrf-1"})
        mocked.post(LOGIN_URL, status=302, headers={"Location": CODE_REDIRECT})
        mocked.post(TOKEN_URL, status=502, body="bad gateway")

        with pytest.raises(CurGasNaturalConnectionError, match="502"):
            await client.async_login()
    await client.close()


async def test_a_400_from_the_token_endpoint_is_still_an_auth_failure():
    """_ensure_token relies on this to fall back from refresh to a full login."""
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mocked.get(AUTHORIZE_URL, status=302, headers={"Location": OAUTH_REDIRECT_URI})
        mocked.get(CSRF_URL, payload={"parameterName": "_csrf", "token": "csrf-1"})
        mocked.post(LOGIN_URL, status=302, headers={"Location": CODE_REDIRECT})
        mocked.post(TOKEN_URL, status=400, payload={"error": "invalid_grant"})

        with pytest.raises(CurGasNaturalAuthError, match="invalid_grant"):
            await client.async_login()
    await client.close()


async def test_a_non_json_error_page_does_not_escape_as_a_decode_error():
    """The CORS filter answers text/plain; json.JSONDecodeError is a ValueError.

    Left unhandled it surfaced as "Unexpected error fetching curgasnatural data"
    with a traceback every poll, and as "unknown" instead of "cannot_connect" in
    the config flow.
    """
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mocked.get(AUTHORIZE_URL, status=302, headers={"Location": OAUTH_REDIRECT_URI})
        mocked.get(
            CSRF_URL,
            status=403,
            body="Invalid CORS request",
            content_type="text/plain",
        )

        with pytest.raises(CurGasNaturalConnectionError):
            await client.async_login()
    await client.close()


# --- submitting a reading ---------------------------------------------------

SEND_READ_URL = re.compile(
    re.escape(f"{OCC_ROOT}/users/current/selfcare/sendMeterRead") + r"\?.*"
)
SUBMIT_CONTRACT_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
SUBMIT_DELIVERY_POINT = "PT1605000000000000XX"


def submit_calls(mocked: aioresponses) -> list:
    """Return the requests made to ``sendMeterRead``, in order."""
    return [
        call
        for key, calls in mocked.requests.items()
        for call in calls
        if key[0] == "POST" and str(key[1]).split("?")[0].endswith("sendMeterRead")
    ]


async def submit(client: CurGasNaturalClient, value: int = 325) -> None:
    """Submit a reading for the placeholder contract."""
    await client.async_submit_reading(
        contract_id=SUBMIT_CONTRACT_ID,
        delivery_point=SUBMIT_DELIVERY_POINT,
        value=value,
    )


async def test_submit_reading_sends_the_portal_form_body():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.post(SEND_READ_URL, payload={})

        await submit(client)
        calls = submit_calls(mocked)

    assert len(calls) == 1
    assert calls[0].kwargs["json"] == {
        "deliveryPoint": SUBMIT_DELIVERY_POINT,
        "contractId": SUBMIT_CONTRACT_ID,
        "energyType": "GAS",
        "vazio": "",
        "ponta": "",
        "cheia": "",
        "simples": "",
        "foraVazio": "",
        "gv": "325",
    }
    assert calls[0].kwargs["headers"]["Authorization"] == "Bearer access-1"
    await client.close()


@pytest.mark.parametrize("body", ["", "OK"])
async def test_submit_reading_accepts_a_success_without_json(body):
    """The success body is not verified live, so it must not be required."""
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.post(SEND_READ_URL, status=201, body=body)

        await submit(client)
    await client.close()


async def test_a_refusal_in_a_success_response_raises_reading_rejected():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.post(
            SEND_READ_URL,
            payload={
                "submittedStatus": "400",
                "submittedDescription": "Leitura  fora do intervalo ",
            },
        )

        with pytest.raises(CurGasNaturalReadingRejected) as err:
            await submit(client)

    assert err.value.status == "400"
    assert err.value.message == "Leitura fora do intervalo"
    await client.close()


async def test_a_refusal_in_an_error_response_raises_reading_rejected():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.post(
            SEND_READ_URL,
            status=400,
            payload={
                "submittedStatus": "Error",
                "submittedDescription": "Leitura inferior à anterior",
            },
        )

        with pytest.raises(CurGasNaturalReadingRejected) as err:
            await submit(client)

    assert err.value.message == "Leitura inferior à anterior"
    await client.close()


async def test_a_refusal_without_a_description_says_so():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.post(SEND_READ_URL, payload={"submittedStatus": "400"})

        with pytest.raises(CurGasNaturalReadingRejected) as err:
            await submit(client)

    assert err.value.message == "no reason given"
    await client.close()


@pytest.mark.parametrize(
    ("status", "body"),
    [(500, "Internal Server Error"), (400, '{"errors": [{"type": "Unknown"}]}')],
)
async def test_an_http_error_that_is_not_a_refusal_is_a_plain_failure(status, body):
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.post(SEND_READ_URL, status=status, body=body)

        with pytest.raises(CurGasNaturalError) as err:
            await submit(client)
        calls = submit_calls(mocked)

    assert not isinstance(err.value, CurGasNaturalReadingRejected)
    # A write is never repeated on a failure the portal may have processed.
    assert len(calls) == 1
    await client.close()


async def test_a_rejected_token_on_submit_logs_in_again_once():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.post(SEND_READ_URL, status=401)
        mock_successful_login(mocked)
        mocked.post(SEND_READ_URL, payload={})

        await submit(client)
        calls = submit_calls(mocked)

    assert len(calls) == 2
    assert calls[0].kwargs["json"] == calls[1].kwargs["json"]
    await client.close()


async def test_a_connection_failure_on_submit_is_not_retried():
    client = CurGasNaturalClient("user@example.pt", "secret")
    with aioresponses() as mocked:
        mock_successful_login(mocked)
        mocked.post(SEND_READ_URL, exception=aiohttp.ClientConnectionError("down"))

        with pytest.raises(CurGasNaturalConnectionError):
            await submit(client)
        calls = submit_calls(mocked)

    assert len(calls) == 1
    await client.close()
