# Verse lookup

A page for looking up Korean (개역개정) and English (ESV) verses. Results can be downloaded as Markdown.

## Bible databases

`KRV.SQLite3` and `ESV.SQLite3` must be supplied locally. They are not in this repository.

The app opens them read-only. Set the paths before starting the server:

```bash
export KRV_PATH=/path/to/KRV.SQLite3
export ESV_PATH=/path/to/ESV.SQLite3
```

## Run

```bash
python3 server.py
```

Open http://127.0.0.1:8765

The server listens on localhost only. Use the dropdowns to add one reference at a time to the text box, or type references yourself. After a lookup, Download Markdown saves `verses.md`.

## Tests

```bash
python3 -m unittest tests/test_lookup.py
```

The lookup tests need the two SQLite files at the paths above, or at the default local paths used by the app.

## Deploy to AWS

The live app runs as a Lambda Function URL in `us-east-1`. The two SQLite files stay in a private S3 bucket and are downloaded when a Lambda instance starts.

This Mac already has the AWS CLI and SAM CLI signed in. From the project folder:

```bash
./scripts/deploy-lambda.sh
```

That script runs the tests, builds the SAM package, deploys the `verse-lookup-lambda` stack, and checks `/health` on the public URL.

Upload replacement Bible files in the same run:

```bash
./scripts/deploy-lambda.sh --upload-bible
```

The current public URL is printed at the end of a successful deploy.

## Remove a deployment

These commands take a public site down. They leave the private Bible files bucket in place.

Remove the Lambda version:

```bash
./scripts/undeploy-lambda.sh --yes
```

Remove the ECS version:

```bash
./scripts/undeploy.sh --yes
```
