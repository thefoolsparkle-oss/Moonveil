# Ark provider adapter

The Ark adapter is server-side only and is registered through a provider definition whose type is `ark`. Base URL, image path, video submit/poll/cancel paths, model or endpoint identifiers and pricing are connection/model configuration—not source-code constants.

The image path implements a URL-result flow. The video path persists the returned task ID and polls it on later runner passes; recovery therefore polls rather than resubmits. The adapter sends the credential only as an HTTP authorization header and converts failures into stable provider error categories.

The configuration follows the official Ark image-generation contract, which accepts a model/endpoint identifier and supports URL or Base64 response formats. Moonveil selects URL results so it can validate before persistence. [Volcano Engine Ark ImageGenerations reference](https://api.volcengine.com/api-docs/view?action=ImageGenerations&serviceCode=ark&version=2024-01-01)
