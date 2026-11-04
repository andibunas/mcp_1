package com.example;

import com.amazonaws.services.lambda.runtime.Context;
import com.amazonaws.services.lambda.runtime.RequestHandler;
import com.amazonaws.services.lambda.runtime.events.APIGatewayV2HTTPEvent;
import com.amazonaws.services.lambda.runtime.events.APIGatewayV2HTTPResponse;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.util.Map;

// Invoked by a Lambda Function URL (payload format 2.0): POST <function-url>/greet
public class FunctionHandler implements RequestHandler<APIGatewayV2HTTPEvent, APIGatewayV2HTTPResponse> {

    private static final ObjectMapper MAPPER = new ObjectMapper()
            .configure(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES, false);

    private final GreetingService greetings = new GreetingService();

    @Override
    public APIGatewayV2HTTPResponse handleRequest(APIGatewayV2HTTPEvent event, Context context) {
        String requestId = header(event, "x-request-id", context.getAwsRequestId());
        String method = event.getRequestContext().getHttp().getMethod();
        String path = event.getRawPath();
        context.getLogger().log("requestId=" + requestId + " " + method + " " + path + "\n");

        if (!"POST".equals(method) || !"/greet".equals(path)) {
            return respond(404, Map.of("error", "Not found: " + method + " " + path), requestId);
        }

        try {
            GreetingRequest input = parseBody(event.getBody());
            return respond(200, greetings.greet(input, requestId), requestId);
        } catch (IllegalArgumentException e) {
            return respond(400, Map.of("error", e.getMessage()), requestId);
        }
    }

    private GreetingRequest parseBody(String body) {
        if (body == null || body.isBlank()) {
            return new GreetingRequest();
        }
        try {
            return MAPPER.readValue(body, GreetingRequest.class);
        } catch (JsonProcessingException e) {
            throw new IllegalArgumentException("Invalid JSON body");
        }
    }

    private APIGatewayV2HTTPResponse respond(int status, Object payload, String requestId) {
        try {
            return APIGatewayV2HTTPResponse.builder()
                    .withStatusCode(status)
                    .withHeaders(Map.of(
                            "Content-Type", "application/json",
                            "X-Request-Id", requestId))
                    .withBody(MAPPER.writeValueAsString(payload))
                    .build();
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("Could not serialize response", e);
        }
    }

    // Function URL headers are lower-cased, so match case-insensitively.
    private String header(APIGatewayV2HTTPEvent event, String name, String fallback) {
        if (event.getHeaders() == null) {
            return fallback;
        }
        return event.getHeaders().entrySet().stream()
                .filter(e -> e.getKey().equalsIgnoreCase(name))
                .map(Map.Entry::getValue)
                .findFirst()
                .orElse(fallback);
    }
}
