# 0009 · Distribution and registries

Draft 0.1 · Exploratory

The interchange unit today is a directory. A consumer can inspect a local copy without contacting a marketplace. Future distribution should keep discovery metadata separate from the immutable package.

A proposed listing identifies publisher, package id, version, snapshot digest, size, target, requested permissions, licensing terms and links to scoped verification reports. Price and popularity can change without changing package bytes. A registry should distinguish publisher assertions from independent results.

## Retrieval scenario

A buyer previews requirements and permissions, reviews terms and explicitly authorizes a purchase. A client fetches the selected snapshot, checks its expected identity, stages it in isolation and repeats inspection locally. If the same version resolves to changed content, stop and surface both identities. Payment authorizes no execution.

Withdrawn releases should remain identifiable in existing reports. Display the withdrawal reason and stop new automatic selection. Never silently substitute another version. Mirrors need an explicit publisher identity mapping before sharing a namespace.

Open questions — Which archive encoding supports safe cross-platform extraction? How should creators describe separate rights for assets, instructions and generated output?
