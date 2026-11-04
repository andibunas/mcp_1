package com.example;

import java.util.List;

public class GreetingResponse {

    private final String message;
    private final String language;
    private final Details details;

    public GreetingResponse(String message, String language, Details details) {
        this.message = message;
        this.language = language;
        this.details = details;
    }

    public String getMessage() {
        return message;
    }

    public String getLanguage() {
        return language;
    }

    public Details getDetails() {
        return details;
    }

    public static class Details {

        private final int nameLength;
        private final String requestId;
        private final List<String> tags;

        public Details(int nameLength, String requestId, List<String> tags) {
            this.nameLength = nameLength;
            this.requestId = requestId;
            this.tags = tags;
        }

        public int getNameLength() {
            return nameLength;
        }

        public String getRequestId() {
            return requestId;
        }

        public List<String> getTags() {
            return tags;
        }
    }
}
