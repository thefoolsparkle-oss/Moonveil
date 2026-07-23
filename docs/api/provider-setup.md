# Provider setup

1. Add an `ark` provider definition and a provider connection with an HTTPS base URL plus configured operation paths.
2. Store its credential through the connection credential endpoint or use `env://NAME` with environment-secret mode.
3. Create a model definition that binds its capability to the connection and provider model/endpoint ID.
4. Request `/generation-estimates`, present the resulting amount/unknown state to the operator, then send the confirmation token to `/generation-jobs`.

The platform defaults to fake-only execution. Real traffic requires `MOONVEIL_ENABLE_REAL_PROVIDERS=true`; credentials are never accepted by the browser-side API client as a persistent value.
