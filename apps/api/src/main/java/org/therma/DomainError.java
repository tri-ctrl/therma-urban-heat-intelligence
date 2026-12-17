package org.therma;

import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;
import org.springframework.dao.DataAccessException;

class DomainError extends RuntimeException {
    final int status;
    DomainError(int status, String message) { super(message); this.status = status; }
}
@RestControllerAdvice
class DomainErrors {
    @ExceptionHandler(DomainError.class)
    ResponseEntity<ProblemDetail> domain(DomainError error) { return response(error.status, error.getMessage()); }
    @ExceptionHandler({HttpMessageNotReadableException.class, MethodArgumentTypeMismatchException.class})
    ResponseEntity<ProblemDetail> malformed(Exception error) { return response(400, "Malformed request"); }
    @ExceptionHandler({DataAccessException.class, org.springframework.transaction.CannotCreateTransactionException.class})
    ResponseEntity<ProblemDetail> database(Exception error) { return response(503, "Project storage unavailable"); }
    private ResponseEntity<ProblemDetail> response(int status, String detail) {
        return ResponseEntity.status(status).cacheControl(CacheControl.noStore()).body(ProblemDetail.forStatusAndDetail(HttpStatusCode.valueOf(status), detail));
    }
}
