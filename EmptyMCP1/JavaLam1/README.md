# JavaLam1

Minimal Java 17 AWS Lambda project (Maven + AWS SAM).

## Layout

- `pom.xml` – dependencies and the shade plugin that builds a fat jar
- `src/main/java/com/example/GreetingService.java` – shared greeting logic
- `src/main/java/com/example/ApiGatewayHandler.java` – entry point for API Gateway (`POST /greet`)
- `src/main/java/com/example/FunctionHandler.java` – entry point for a Lambda Function URL (`POST /greet`)
- `GreetingRequest` / `GreetingResponse` – typed input and output POJOs
- `template.yaml` – SAM template that deploys the jar with both entry points
- `events/` – sample events for local testing

## Prerequisites

- JDK 17+ (`brew install openjdk@17`)
- Maven (`brew install maven`)
- AWS CLI configured (`aws configure`)
- AWS SAM CLI (`brew install aws-sam-cli`)

## Build

```bash
mvn clean package
```

Produces `target/JavaLam1-1.0.jar`.

## Test locally

```bash
sam local invoke ApiGatewayFunction --event events/greet.json
sam local invoke FunctionUrlFunction --event events/function-url.json
```

Or run the API locally and call it (`sam local start-api` does not serve Function URLs; test those after deploy):

```bash
sam local start-api
curl -X POST http://127.0.0.1:3000/greet \
  -H 'Content-Type: application/json' -H 'X-Request-Id: abc-123' \
  -d '{"name":"Andi","language":"es"}'
```

## Deploy

```bash
sam deploy --guided
```

Follow the prompts once (stack name, region, allow IAM role creation). Later, just run `sam deploy`.

## Invoke in AWS

```bash
aws lambda invoke --function-name <deployed-function-name> \
  --payload '{"name":"Andi"}' --cli-binary-format raw-in-base64-out out.json
cat out.json
```

## Learning notes

- **Handler string:** `com.example.ApiGatewayHandler::handleRequest` = `package.Class::method`. Each function in the template points at its own class.
- **Two entry points, one jar:** both functions use the same `target/JavaLam1-1.0.jar` and differ only in `Handler` and their trigger (`Api` event vs `AWS::Lambda::Url`).
- **Original direct-invoke style:** a handler that takes a plain JSON object and returns a plain object, with no HTTP wrapper. It is called with `aws lambda invoke`, the SDK, or another AWS service.
- **Interface:** `RequestHandler<I, O>` – Lambda deserializes the event into `I` and serializes the return value `O` to JSON.
- **API Gateway events:** `APIGatewayProxyRequestEvent` gives you headers, query strings, and the body as a string. `APIGatewayProxyResponseEvent` needs `statusCode`, `headers`, and `body` (a string).
- **Complex bodies:** Jackson (`ObjectMapper`) turns your POJOs into the JSON string placed in the response body.
- **Fat jar:** the shade plugin bundles dependencies so the zip Lambda gets is self-contained.
- **Cold starts:** Java is slower to start than Node/Python; keep dependencies small and raise `MemorySize` if latency matters.
