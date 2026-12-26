# CI execution time

Confirmed wins: 0. Demonstrated savings: 0 execution seconds per job, excluding queue time.

The only workflow, .github/workflows/ci.yml, cancels superseded runs by ref and limits the single job to 15 minutes. Checkout v7.0.1 and setup-python v7.1.0 use release tags covered by actions.lock. Python 3.14 runs one suite, one mypy check and one package build. No duplicate builds, Nix, Cargo, single-job flags or explicit source builds appear.

The pipx Poetry 2.5.3 install and locked dependency install have no explicit cache. Cache restore and save costs need comparison with cold installs on matching runners. Local Python 3.12 unittest times exclude installation and cannot establish a net saving. No workflow or lock change is justified by these measurements.
