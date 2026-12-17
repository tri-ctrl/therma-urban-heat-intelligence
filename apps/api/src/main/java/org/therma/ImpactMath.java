package org.therma;

/** ALG0161.0.0: scalar DiD arithmetic; scientific identification is a separate gate. */
final class ImpactMath {
    static Double difference(Double targetBefore,Double targetAfter,Double controlBefore,Double controlAfter) {
        if(targetBefore==null || targetAfter==null || controlBefore==null || controlAfter==null)return null;
        for(double v:new double[]{targetBefore,targetAfter,controlBefore,controlAfter})if(!Double.isFinite(v))throw new DomainError(422,"Finite period observations required");
        double result=(targetAfter-targetBefore)-(controlAfter-controlBefore);
        if(!Double.isFinite(result))throw new DomainError(422,"Unsupported numerical domain");return result;
    }
}
