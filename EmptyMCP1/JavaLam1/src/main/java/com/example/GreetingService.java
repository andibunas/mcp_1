package com.example;

import java.util.List;
import java.util.Map;

public class GreetingService {

    private static final Map<String, String> GREETINGS = Map.of(
            "en", "Hello",
            "es", "Hola",
            "fr", "Bonjour"
    );

    public GreetingResponse greet(GreetingRequest input, String requestId) {
        String name = input.getName() != null ? input.getName() : "world";
        String language = input.getLanguage() != null ? input.getLanguage() : "en";

        if (!GREETINGS.containsKey(language)) {
            throw new IllegalArgumentException("Unsupported language: " + language);
        }

        return new GreetingResponse(
                GREETINGS.get(language) + ", " + name + "!",
                language,
                new GreetingResponse.Details(name.length(), requestId, List.of("greeting", language))
        );
    }
}
