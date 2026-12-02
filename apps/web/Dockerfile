FROM nginx:1.28-alpine AS runtime
COPY index.html /usr/share/nginx/html/index.html
EXPOSE 80
FROM runtime AS test
RUN test -s /usr/share/nginx/html/index.html && grep -q THERMA /usr/share/nginx/html/index.html
FROM runtime AS final
