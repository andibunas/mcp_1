package com.example;

import com.amazonaws.services.lambda.runtime.Context;
import com.amazonaws.services.lambda.runtime.RequestHandler;
import com.amazonaws.services.lambda.runtime.events.APIGatewayProxyRequestEvent;
import com.amazonaws.services.lambda.runtime.events.APIGatewayProxyResponseEvent;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.util.Map;

// Invoked by API Gateway (REST API, proxy integration): POST /greet
public class ApiGatewayHandler implements RequestHandler<APIGatewayProxyRequestEvent, APIGatewayProxyResponseEvent> {

    private static final ObjectMapper MAPPER = new ObjectMapper()
            .configure(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES, false);

    private final GreetingService greetings = new GreetingService();

    @Override
    public APIGatewayProxyResponseEvent handleRequest(APIGatewayProxyRequestEvent event, Context context) {
        String requestId = header(event, "X-Request-Id", context.getAwsRequestId());
        context.getLogger().log("requestId=" + requestId + " path=" + event.getPath() + "\n");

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

    private APIGatewayProxyResponseEvent respond(int status, Object payload, String requestId) {
        try {
            return new APIGatewayProxyResponseEvent()
                    .withStatusCode(status)
                    .withHeaders(Map.of(
                            "Content-Type", "application/json",
                            "X-Request-Id", requestId))
                    .withBody(MAPPER.writeValueAsString(payload));
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("Could not serialize response", e);
        }
    }

    private String header(APIGatewayProxyRequestEvent event, String name, String fallback) {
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
