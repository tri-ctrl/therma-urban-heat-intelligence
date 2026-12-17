package org.therma;

import jakarta.servlet.*;
import jakarta.servlet.http.*;
import java.io.*;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

/** Bound JSON input before parsing; project responses must never be cached. */
@Component
class ApiRequestFilter extends OncePerRequestFilter {
    private final String internalToken;
    ApiRequestFilter(@org.springframework.beans.factory.annotation.Value("${therma.catalog.token}") String internalToken) { this.internalToken=internalToken; }
    private final java.util.concurrent.Semaphore uploadSlots = new java.util.concurrent.Semaphore(2);
    @Override protected boolean shouldNotFilter(HttpServletRequest request) { return !request.getRequestURI().startsWith("/api/v1/") && !request.getRequestURI().startsWith("/internal/jobs/"); }
    @Override protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain) throws ServletException, IOException {
        response.setHeader("Cache-Control", "no-store");
        if (request.getRequestURI().startsWith("/internal/jobs/")) {
            String supplied=request.getHeader("X-Therma-Service-Token");
            if (internalToken.isBlank() || supplied==null || !java.security.MessageDigest.isEqual(internalToken.getBytes(java.nio.charset.StandardCharsets.UTF_8),supplied.getBytes(java.nio.charset.StandardCharsets.UTF_8))) {
                SecurityConfig.problem(response,403,"Internal service authentication required"); return;
            }
        }
        if (!java.util.List.of("POST", "PUT", "PATCH").contains(request.getMethod())) { chain.doFilter(request, response); return; }
        int limit = request.getMethod().equals("PUT") && request.getRequestURI().matches("/api/v1/datasets/[0-9a-fA-F-]{36}/content") ? 33_554_432 : 1_048_576;
        boolean upload = limit > 1_048_576;
        if (upload && !uploadSlots.tryAcquire()) { SecurityConfig.problem(response, 429, "Two uploads are already active; retry later"); return; }
        try {
        byte[] body = request.getInputStream().readNBytes(limit + 1);
        if (body.length > limit) { SecurityConfig.problem(response, 413, "Request exceeds the endpoint byte limit"); return; }
        chain.doFilter(new HttpServletRequestWrapper(request) {
            @Override public ServletInputStream getInputStream() {
                ByteArrayInputStream input = new ByteArrayInputStream(body);
                return new ServletInputStream() {
                    public int read() { return input.read(); }
                    public boolean isFinished() { return input.available() == 0; }
                    public boolean isReady() { return true; }
                    public void setReadListener(ReadListener listener) { throw new UnsupportedOperationException(); }
                };
            }
            @Override public BufferedReader getReader() { return new BufferedReader(new InputStreamReader(getInputStream(), java.nio.charset.StandardCharsets.UTF_8)); }
        }, response);
        } finally { if (upload) uploadSlots.release(); }
    }
}
