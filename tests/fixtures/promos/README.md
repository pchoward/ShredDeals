# Wave D promo checks

Run `python -m unittest -v test_promo_corpus` from the repository root. The replay
uses December 13, 2026 UTC. It never contacts stores, an inbox or an AI service.
Keep only the public offer wording, store and redemption terms. Omit recipients,
message identifiers, tracking links and personalized codes.

SkateWarehouse, Christy and Smith use excerpts preserved in `test_promos.py`.
The evo announcement is from `test_evo_member_deals.py`. The real offer is
automatic. The browser fixture separately exercises the example MEMBER30 code.
The Tactics reminder uses the subject and reduced copy from #510. The other
examples reconstruct public terms or isolate an exclusion. They are not raw mail.

Add cases with either a banner or a list of subject/text pairs, plus the complete
expected offers without transport metadata. Use an empty list for exclusions.
Review expected terms against the source before changing them. When D-C3 lands,
replay these same cases against its validator with recorded model responses.

The adjacent-tier test combines three reconstructed Dan's Comp lines. It flags
the exact known minimum mix-up as skipped until fixed. Remove that branch with
the parser fix. The separate-message cases already require the correct amounts.

To run the existing controls check alone with the CI dependencies installed:

```sh
python ci/build_preview.py /tmp/dx1-site
python ci/build_audit_fixtures.py /tmp/dx1-fixtures
node ci/check_promo_strip.cjs /tmp/dx1-site /tmp/dx1-results /tmp/dx1-fixtures/promo-strip.html
```

Add Top deals coverage when D-A2 publishes its strip.
