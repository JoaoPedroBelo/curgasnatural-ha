# Contract: portal `sendMeterRead` (consumed)

```text
POST {OCC}/occ/v2/galpcurarea/users/current/selfcare/sendMeterRead?lang=pt&curr=EUR
Authorization: Bearer <token>
Content-Type: application/json

{"deliveryPoint": "PT1605000000000000XX", "contractId": "<guid>",
 "energyType": "GAS", "vazio": "", "ponta": "", "cheia": "", "simples": "",
 "foraVazio": "", "gv": "325"}
```

Refusal (from the front-end code; HTTP status not verified):

```json
{"submittedStatus": "400", "submittedDescription": "<reason>"}
```

`submittedStatus` may also read `"Error"`. The success body is not verified.
