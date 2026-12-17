package org.therma;

import java.util.List;
import java.util.Collection;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.convert.converter.Converter;
import org.springframework.security.authentication.AbstractAuthenticationToken;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.oauth2.core.*;
import org.springframework.security.oauth2.jwt.*;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.web.SecurityFilterChain;

@Configuration
@org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity
class SecurityConfig {
    @Bean JwtDecoder jwtDecoder(@Value("${therma.oidc.issuer}") String issuer,
                               @Value("${therma.oidc.jwks}") String jwks,
                               @Value("${therma.oidc.audience}") String audience) {
        NimbusJwtDecoder decoder = NimbusJwtDecoder.withJwkSetUri(jwks).build();
        decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(
            JwtValidators.createDefaultWithIssuer(issuer), jwt ->
                jwt.getAudience().contains(audience) && jwt.getExpiresAt() != null &&
                jwt.getSubject() != null && !jwt.getSubject().isBlank() && jwt.getSubject().length() <= 255
                ? OAuth2TokenValidatorResult.success()
                : OAuth2TokenValidatorResult.failure(new OAuth2Error("invalid_token"))));
        return decoder;
    }
    static final Converter<Jwt, AbstractAuthenticationToken> ROLES = jwt -> {
        Map<String, Object> realm = jwt.getClaimAsMap("realm_access");
        Object raw = realm == null ? null : realm.get("roles");
        List<SimpleGrantedAuthority> roles = raw instanceof Collection<?> values ? values.stream()
            .filter(role -> List.of("admin", "planner", "analyst", "reviewer").contains(role))
            .map(role -> new SimpleGrantedAuthority("ROLE_" + role)).toList() : List.of();
        return new JwtAuthenticationToken(jwt, roles);
    };
    @Bean SecurityFilterChain security(HttpSecurity http) throws Exception {
        return http.csrf(csrf -> csrf.disable())
            .sessionManagement(session -> session.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .authorizeHttpRequests(auth -> auth.requestMatchers("/actuator/health/**", "/error", "/internal/jobs/**").permitAll()
                .requestMatchers("/api/v1/**").authenticated().anyRequest().denyAll())
            .oauth2ResourceServer(oauth -> oauth.jwt(jwt -> jwt.jwtAuthenticationConverter(ROLES))
                .authenticationEntryPoint((req, res, error) -> {
                    res.setHeader("WWW-Authenticate", "Bearer");
                    problem(res, 401, "Authentication required");
                }))
            .exceptionHandling(errors -> errors.accessDeniedHandler((req, res, error) -> problem(res, 403, "Access denied")))
            .build();
    }
    static void problem(jakarta.servlet.http.HttpServletResponse response, int status, String title) throws java.io.IOException {
        response.setStatus(status);
        response.setContentType("application/problem+json");
        response.setHeader("Cache-Control", "no-store");
        response.getWriter().write("{\"type\":\"about:blank\",\"status\":" + status + ",\"title\":\"" + title + "\"}");
    }
}
