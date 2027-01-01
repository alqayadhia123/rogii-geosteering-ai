# Methodology and research boundaries

## Synthetic task construction

The generator creates a synthetic typewell GR curve and horizontal-well trajectories. A synthetic TVT target is derived from a constructed top-elevation trend and the well Z coordinate. The pre-PS segment is exposed through `TVT_input`; post-PS values are hidden from test-well files.

## GR matching heuristic

The GR-matching method:

1. obtains a `lin_top` TVT baseline;
2. evaluates local candidate TVT shifts over a sliding window;
3. compares horizontal-well GR with interpolated, lightly smoothed typewell GR;
4. chooses the shift with minimum mean squared GR mismatch;
5. median-filters the selected shifts and interpolates them along the post-PS interval.

Candidate shifts are restricted to the typewell TVT domain to avoid silent interpolation extrapolation. This remains a heuristic: repeated GR motifs, non-unique correlations, stratigraphic changes, and uncertainty are not fully modeled.

## Non-claims

This synthetic setup does not establish real-world geological validity, external data compatibility, or competition performance. A future real-data study requires lawful data access, documented provenance, well-level validation splits, leakage audits, and uncertainty analysis.
