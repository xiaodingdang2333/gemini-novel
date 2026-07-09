# Sample Requests

Put pending server sample requests in `sample-requests/pending/`.

Each file must follow:

`server-integration/schemas/sample-request.schema.json`

Required book identity format in user-facing lists:

`《书名》—作者：XXX`

The server may automatically acquire only legally allowed materials. If a target
book cannot be legally acquired by automation, the result must be marked
`manual_material_required`.

Automatic acquisition requires an explicit allowed basis, such as
`user_authorized_material`, `official_download`, `open_license`, `public_domain`,
or `automation_allowed`, plus `automation_allowed: true`. Requests without this
evidence are treated as manual material by the server worker.
