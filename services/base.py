import psycopg2
from exceptions import InvalidStageTransition, CylinderNotFoundError, BusinessRuleViolation

class BaseStageService:
    STAGE_SEQUENCE = [
        "Registration",
        "Degassing",
        "Visual Inspection",
        "Internal Inspection",
        "Hydro Test",
        "Valve Replacement",
        "Leak Test",
        "Painting & Dispatch"
    ]

    def __init__(self, conn):
        self.conn = conn
        self.conn.autocommit = False # Ensure manual transactions

    def _get_cylinder(self, cylinder_id: str):
        with self.conn.cursor() as cur:
            cur.execute("SELECT cylinder_id, current_stage, status FROM cylinders WHERE cylinder_id = %s", (cylinder_id,))
            row = cur.fetchone()
            if not row:
                raise CylinderNotFoundError(f"Cylinder {cylinder_id} not found")
            return {"cylinder_id": row[0], "current_stage": row[1], "status": row[2]}

    def _validate_transition(self, cylinder: dict, target_stage: str):
        if cylinder['status'] in ['Failed', 'Rejected']:
            raise InvalidStageTransition(f"Cylinder {cylinder['cylinder_id']} is already {cylinder['status']}")

        current_idx = self.STAGE_SEQUENCE.index(cylinder['current_stage'])
        target_idx = self.STAGE_SEQUENCE.index(target_stage)

        if not (target_idx == current_idx or target_idx == current_idx + 1):
            raise InvalidStageTransition(
                f"Invalid transition from {cylinder['current_stage']} to {target_stage}. "
                f"Allowed stages: {cylinder['current_stage']} (re-run) or {self.STAGE_SEQUENCE[current_idx + 1]}"
            )

    def _log_stage(self, cylinder_id: str, stage_name: str, parameters: dict, result: str):
        import json
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO stage_logs (cylinder_id, stage_name, parameters, stage_result) VALUES (%s, %s, %s, %s)",
                (cylinder_id, stage_name, json.dumps(parameters), result)
            )

    def _audit_transition(self, cylinder: dict, new_stage: str):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO audit_log (cylinder_id, previous_stage, new_stage) VALUES (%s, %s, %s)",
                (cylinder['cylinder_id'], cylinder['current_stage'], new_stage)
            )
            cur.execute(
                "UPDATE cylinders SET current_stage = %s, updated_at = CURRENT_TIMESTAMP WHERE cylinder_id = %s",
                (new_stage, cylinder['cylinder_id'])
            )
