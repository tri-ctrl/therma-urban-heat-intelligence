package org.therma;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest(properties={"spring.flyway.enabled=false", "spring.datasource.url=jdbc:postgresql://127.0.0.1:1/missing?connectTimeout=1", "therma.catalog.token=internal-test-fixture"})
@AutoConfigureMockMvc
class JobAuthorizationTest {
    @Autowired MockMvc mvc;
    @Test void internalEndpointsRequireServiceIdentityBeforeDatabaseAccess() throws Exception {
        mvc.perform(post("/internal/jobs/claim").contentType("application/json").content("{\"workerId\":\"fixture\"}"))
            .andExpect(status().isForbidden()).andExpect(content().contentTypeCompatibleWith("application/problem+json"));
        mvc.perform(post("/internal/jobs/claim").header("X-Therma-Service-Token","wrong").contentType("application/json").content("{\"workerId\":\"fixture\"}"))
            .andExpect(status().isForbidden());
    }
    @Test void externalJobsRequireOidc() throws Exception {
        mvc.perform(get("/api/v1/jobs?projectId=00000000-0000-0000-0000-000000000000")).andExpect(status().isUnauthorized());
        mvc.perform(post("/api/v1/analysis/runs").contentType("application/json").content("{}" )).andExpect(status().isUnauthorized());
    }
}
