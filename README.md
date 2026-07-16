# REST Assured API Testing Full Course 2026

Source code and exercises for the professional YouTube course:
**REST Assured API Testing Full Course 2026 (Java) | Beginner to Framework + AI**.

The repository contains an executable API lab, a deterministic local Books API,
OpenAPI contract, CI workflow, AI-assisted test-design example, and the reusable
course-production scripts.

![Course thumbnail](youtube/thumbnail.jpg)

## Verified technical baseline

- REST Assured `6.0.0`
- Java `17+` source compatibility
- Maven
- JUnit Jupiter
- Gson serialization
- JSON Schema validation
- A deterministic local Books API built with the JDK HTTP server
- `28` passing automated tests

REST Assured 6 raises the baseline to Java 17. Teams still constrained to Java 8
should use the maintained REST Assured 5.5.x line; `5.5.7` is the compatibility
release current when this course was produced.

## Run the lab

```bash
git clone https://github.com/mitchell1972/rest-assured-api-testing-full-course-2026.git
cd rest-assured-api-testing-full-course-2026
mvn clean test
```

The suite starts its own local API on a random port. It does not depend on a public
demo service, account, Docker daemon, or network access after Maven dependencies
have been downloaded.

## Course production pipeline

The optional production scripts read `OPENAI_API_KEY` from the environment or a
local `.env.local` file. Never commit the key.

```bash
python3 tools/generate_course_content.py
python3 tools/ai_test_designer.py
python3 tools/generate_audio.py
python3 tools/generate_sora_intro.py
python3 tools/render_course.py
```

OpenAI is used for structured lesson drafting, professional narration, a short
photorealistic Sora opening, and the bounded OpenAPI test-design exercise. The
executable code and final outputs are independently checked. The video should be
marked as containing altered or synthetic content when uploaded to YouTube.

## Finished deliverables

The completed `02:15:21` course master is:

`artifacts/rest-assured-api-testing-full-course-2026.mp4`

The upload package is under `youtube/`, and the English caption file is:

`artifacts/rest-assured-api-testing-full-course-2026.srt`

See `PRODUCTION_REPORT.md` for verification results and `youtube/UPLOAD_CHECKLIST.md` before
publishing. Generated video and audio binaries are deliberately excluded from Git because they can
be reproduced from the source pipeline and are distributed through YouTube rather than this code
repository.

## Repository structure

```text
src/test/java/       REST Assured examples and deterministic local API
src/test/resources/  JSON Schema contracts
openapi/             OpenAPI 3.1 course contract
.github/workflows/   Java 17 and Java 21 CI
tools/               OpenAI and rendering pipeline
youtube/             Title, description, tags, chapters, thumbnail, checklist
```

## Coverage

The course covers HTTP and REST foundations; project setup; GET, POST, PUT, PATCH,
and DELETE; path/query/form inputs; headers and cookies; JSON and XML; Hamcrest;
JsonPath and XmlPath; extraction; POJO mapping; generic deserialization; JSON
Schema; multipart; Basic and bearer authentication; TLS and proxies; specifications;
filters; configuration; test isolation; negative and boundary testing; parameterised
testing; parallelism and flakiness; framework layering; Maven and GitHub Actions;
service virtualisation; contract/performance/security boundaries; Spring modules;
Kotlin; and safe AI-assisted test design.

## License

MIT. REST Assured itself is a separate open-source project governed by its own licence.
