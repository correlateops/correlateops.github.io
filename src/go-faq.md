# Common questions

## Can the PHP and Go dashboards share a database?

Use a separate database for each edition, including [Laravel Rust](https://github.com/correlateops/laravel-rust). Their monitoring tables have overlapping names and different schemas. Check the [driver matrix](docs/database-compatibility.md#driver-matrix) before you install.

## Where is the Go package documentation?

Start with [installation](README.md#installation) and [capture settings](docs/capture.md). The [Go module index](https://pkg.go.dev/github.com/correlateops/laravel-go?tab=versions) lists versions. The package uses the [Community License](LICENSE), so pkg.go.dev currently limits the documentation it displays.

## Which package do I register?

Import the module and add `correlateops.New()` to your existing `laravel.Options.Packages` list. Keep your other packages and middleware. Run [preflight](README.md#installation) before applying migrations.

## Why is my first rule showing zero matches?

New rules start with future arrivals. Create the rule first, then generate an event in a development app with notifications disabled. For queued storage, wait for the worker to write the event before running detection. Check the [first alert example](docs/rules.md#open-a-first-alert-with-a-named-custom-event).

## Why did a slow query miss the threshold?

A rule requiring longer than 150 ms excludes a query that took exactly 150 ms. Check that the [collector](docs/capture.md#choose-what-to-capture) records the events you want to count. Review [grouping, windows and cooldown](docs/rules.md#control-alert-frequency-and-recovery).

## How do I try a notification safely?

Keep external channels disabled. Use a local preview under Setup and read the [notification guide](README.md#test-a-notification) before enabling any destination. Live tests contact the selected provider.
