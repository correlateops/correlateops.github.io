# Common questions

## Do I need another server?

No. Local monitoring uses Laravel’s database connection. Start with the [installation guide](README.md#installation) and enable the collectors you want under Settings. If you also run [Laravel Go](https://github.com/correlateops/laravel-go) or [Laravel Rust](https://github.com/correlateops/laravel-rust), give each edition a separate database.

## Can I sign in with my application user?

Create a dashboard administrator during installation. Dashboard accounts are independent of application users. The [dashboard guide](INSTALL.md#enable-the-dashboard) covers access, passwords and custom paths.

## What should I check if five slow queries triggered no alert?

Check the enabled rule’s duration, time window and filters. A threshold of five in ten minutes can be missed if three events fall in one window and two in the next. Check detection and queue progress, then open the [missing alert guide](INSTALL.md#investigate-a-missing-alert).

## Can I test an alert without sending email?

Yes. Use a disposable development app with no outbound channels configured. Follow [Verify your first alert](README.md#verify-your-first-alert) and keep the rule dashboard-only. The test stores a real event.

## What information is captured?

Review the [data inventory](docs/data-inventory.md) before enabling more collectors. Use the [storage settings](INSTALL.md#retention-and-failure-behavior) to control retention. Review access to the database, backups and dashboard with your team.

## How do I update an existing installation?

Read the [release notes](CHANGELOG.md) and [upgrade guide](docs/upgrade.md) before changing versions. Keep any previous private settings available during the database-backed settings upgrade.
