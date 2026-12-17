package org.therma;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;

@SpringBootTest(properties={"spring.flyway.enabled=false", "spring.datasource.url=jdbc:postgresql://127.0.0.1:1/missing?connectTimeout=1"})
@AutoConfigureMockMvc
class AuthorizationTest {
    @Autowired MockMvc mvc;
    @Test void domainRequiresAuthentication() throws Exception {
        mvc.perform(get("/api/v1/projects")).andExpect(status().isUnauthorized()).andExpect(content().contentTypeCompatibleWith("application/problem+json"));
        mvc.perform(get("/api/v1/projects").header("Authorization", "Bearer invalid")).andExpect(status().isUnauthorized());
    }
    @Test void reviewerCannotCreateProjects() throws Exception {
        mvc.perform(post("/api/v1/projects").with(jwt()).contentType("application/json").content("{\"name\":\"Review\",\"dataMode\":\"REAL\"}"))
            .andExpect(status().isForbidden());
    }
}
