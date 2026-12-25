# Common questions

## Which Laravel Rust version and database do I need?

CorrelateOps 0.1.0 uses Laravel Rust **0.5.0**. The host selects SQLite, PostgreSQL or MySQL. Use a separate database for each edition of CorrelateOps. The PHP, Go and Rust schemas differ. See [compatibility and databases](docs/compatibility.md).

## I added the crate. Why is the dashboard missing?

[Register the provider](README.md#register-the-provider) in `src/app.rs` and keep the default dashboard feature enabled. Run `laravel correlateops:install --json` to check the database. Review every pending host migration before applying it. Create a [dashboard administrator](docs/operations.md#dashboard-administrators) and sign in at `/correlateops/login`. Application users have separate accounts.

## Where are my slow requests and queries?

[Enable the timing collectors](README.md#trace-a-slow-operation) and restart long-running processes. In **Settings**, check the effective thresholds. Generate new activity and open **Performance**. A capture threshold of 500 ms includes exactly 500 ms. A rule set to **Longer than** 500 ms excludes that same event. See [how thresholds work](docs/rules.md#interpret-the-numbers).

## Why did my test event create no alert?

`laravel correlateops:test` writes a custom event. The [Repeated exceptions rule](README.md#first-alert) counts new reported exceptions after activation. Trigger the same reportable failure three times in one 15-minute UTC window. Check the [scheduler](docs/operations.md#scheduler) and inspect **Signals** for groups below the threshold.

## Do I need a queue worker for monitoring?

Direct capture is the default. The scheduler evaluates rules and drains [optional queued capture](docs/operations.md#optional-queued-capture). Your application's own asynchronous jobs use their usual queue workers. Check [diagnostics](docs/operations.md#diagnose-a-problem) if detection falls behind.

## How can I test alerts without sending email?

Start with a dashboard-only rule and leave notification channels unselected. Open the alert to inspect its evidence. To add email later, configure the [destination and mailer](docs/rules.md#choose-a-destination), then select the channel on the rule. The log mailer only records a preview.

## Where can I find the Rust API?

Use the [API reference](https://docs.rs/correlateops-laravel-rust/0.1.0/) for the provider, collectors and event helpers. See [crates.io](https://crates.io/crates/correlateops-laravel-rust) for published versions and the [Community License](LICENSE) for usage terms.
