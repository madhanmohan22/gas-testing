from datetime import datetime, date, timedelta
from services.base import BaseStageService
from exceptions import LPGTestingError, BusinessRuleViolation

class TestingService(BaseStageService):
    
    def register_cylinder(self, cylinder_id: str, manufacturer: str, manufacturing_date: date, batch_number: str):
        """Module 1: Registration"""
        with self.conn.cursor() as cur:
            # Check for duplicate
            cur.execute("SELECT 1 FROM cylinders WHERE cylinder_id = %s", (cylinder_id,))
            if cur.fetchone():
                raise LPGTestingError(f"Cylinder {cylinder_id} already exists")

            # Business Rule: next_test_due = last_test_date + 3 years
            next_due = manufacturing_date + timedelta(days=3*365)

            cur.execute(
                "INSERT INTO cylinders (cylinder_id, manufacturer, manufacturing_date, last_test_date, next_test_due, batch_number, current_stage, status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (cylinder_id, manufacturer, manufacturing_date, manufacturing_date, next_due, batch_number, "Registration", "In Testing")
            )
            
            cylinder = {"cylinder_id": cylinder_id, "current_stage": "Registration", "status": "In Testing"}
            
            # Transition to Degassing
            self._log_stage(cylinder_id, "Registration", {"manufacturer": manufacturer, "batch": batch_number}, "Pass")
            self._audit_transition(cylinder, "Degassing")
            self.conn.commit()
            return cylinder

    def degassing(self, cylinder_id: str, residual_gas_level: float, valve_removed: bool):
        """Module 2: Degassing"""
        cylinder = self._get_cylinder(cylinder_id)
        self._validate_transition(cylinder, "Degassing")

        safe_threshold = 0.5
        status = "Done" if (residual_gas_level < safe_threshold and valve_removed) else "Pending"
        
        params = {
            "residual_gas_level": residual_gas_level,
            "valve_removed": valve_removed,
            "degassing_status": status
        }

        if status != "Done":
            self._log_stage(cylinder_id, "Degassing", params, "Fail")
            self.conn.commit()
            raise BusinessRuleViolation("Degassing incomplete or gas level too high")

        self._log_stage(cylinder_id, "Degassing", params, "Pass")
        self._audit_transition(cylinder, "Visual Inspection")
        self.conn.commit()

    def visual_inspection(self, cylinder_id: str, dent_level: int, bulge_flag: bool, corrosion_level: int, fire_damage: bool, inspector_id: str):
        """Module 3: Visual Inspection"""
        cylinder = self._get_cylinder(cylinder_id)
        self._validate_transition(cylinder, "Visual Inspection")

        params = {
            "dent_level": dent_level,
            "bulge_flag": bulge_flag,
            "corrosion_level": corrosion_level,
            "fire_damage": fire_damage,
            "inspector_id": inspector_id
        }

        fail = False
        if fire_damage or dent_level > 4 or corrosion_level > 4:
            fail = True

        if fail:
            with self.conn.cursor() as cur:
                cur.execute("UPDATE cylinders SET status = 'Rejected', updated_at = CURRENT_TIMESTAMP WHERE cylinder_id = %s", (cylinder_id,))
            self._log_stage(cylinder_id, "Visual Inspection", params, "Fail")
            self.conn.commit()
            raise BusinessRuleViolation("Visual Inspection Failed: Cylinder Rejected")

        self._log_stage(cylinder_id, "Visual Inspection", params, "Pass")
        self._audit_transition(cylinder, "Internal Inspection")
        self.conn.commit()

    def internal_inspection(self, cylinder_id: str, internal_rust_level: int, pitting_depth: float):
        """Module 4: Internal Inspection"""
        cylinder = self._get_cylinder(cylinder_id)
        self._validate_transition(cylinder, "Internal Inspection")

        params = {
            "internal_rust_level": internal_rust_level,
            "pitting_depth": pitting_depth
        }

        rust_threshold = 3
        if internal_rust_level > rust_threshold:
            with self.conn.cursor() as cur:
                cur.execute("UPDATE cylinders SET status = 'Rejected', updated_at = CURRENT_TIMESTAMP WHERE cylinder_id = %s", (cylinder_id,))
            self._log_stage(cylinder_id, "Internal Inspection", params, "Fail")
            self.conn.commit()
            raise BusinessRuleViolation("Internal Inspection Failed: High Rust Level")

        self._log_stage(cylinder_id, "Internal Inspection", params, "Pass")
        self._audit_transition(cylinder, "Hydro Test")
        self.conn.commit()

    def hydro_test(self, cylinder_id: str, test_pressure: float, expansion_value: float, permanent_expansion: float, leakage_flag: bool):
        """Module 5: Hydro Test (CORE)"""
        cylinder = self._get_cylinder(cylinder_id)
        self._validate_transition(cylinder, "Hydro Test")

        params = {
            "test_pressure": test_pressure,
            "expansion_value": expansion_value,
            "permanent_expansion": permanent_expansion,
            "leakage_flag": leakage_flag
        }

        allowed_limit = 10.0
        if leakage_flag or permanent_expansion > allowed_limit:
            with self.conn.cursor() as cur:
                cur.execute("UPDATE cylinders SET status = 'Rejected', updated_at = CURRENT_TIMESTAMP WHERE cylinder_id = %s", (cylinder_id,))
            self._log_stage(cylinder_id, "Hydro Test", params, "Fail")
            self.conn.commit()
            raise BusinessRuleViolation("Hydro Test Failed: Cylinder Rejected")

        self._log_stage(cylinder_id, "Hydro Test", params, "Pass")
        self._audit_transition(cylinder, "Valve Replacement")
        self.conn.commit()

    def valve_replacement(self, cylinder_id: str, valve_type: str, valve_batch: str, torque_value: float, valve_test_result: str):
        """Module 6: Valve Replacement"""
        cylinder = self._get_cylinder(cylinder_id)
        self._validate_transition(cylinder, "Valve Replacement")

        params = {
            "valve_type": valve_type,
            "valve_batch": valve_batch,
            "torque_value": torque_value,
            "valve_test_result": valve_test_result
        }

        if not (140 <= torque_value <= 160) or valve_test_result != "Pass":
            self._log_stage(cylinder_id, "Valve Replacement", params, "Fail")
            self.conn.commit()
            raise BusinessRuleViolation("Valve Replacement Failed: Invalid Torque or Test Result")

        self._log_stage(cylinder_id, "Valve Replacement", params, "Pass")
        self._audit_transition(cylinder, "Leak Test")
        self.conn.commit()

    def leak_test(self, cylinder_id: str, leak_detected: bool, detection_method: str):
        """Module 7: Leak Test"""
        cylinder = self._get_cylinder(cylinder_id)
        self._validate_transition(cylinder, "Leak Test")

        params = {
            "leak_detected": leak_detected,
            "detection_method": detection_method
        }

        if leak_detected:
            with self.conn.cursor() as cur:
                cur.execute("UPDATE cylinders SET status = 'Rejected', updated_at = CURRENT_TIMESTAMP WHERE cylinder_id = %s", (cylinder_id,))
            self._log_stage(cylinder_id, "Leak Test", params, "Fail")
            self.conn.commit()
            raise BusinessRuleViolation("Leak Test Failed: Cylinder Rejected")

        self._log_stage(cylinder_id, "Leak Test", params, "Pass")
        self._audit_transition(cylinder, "Painting & Dispatch")
        self.conn.commit()

    def painting_and_dispatch(self, cylinder_id: str, paint_status: str, dispatch_date: date):
        """Module 8: Painting & Dispatch"""
        cylinder = self._get_cylinder(cylinder_id)
        self._validate_transition(cylinder, "Painting & Dispatch")

        month = datetime.now().month
        year_suffix = str(datetime.now().year + 3)[2:]
        quarters = {
            1: "A", 2: "A", 3: "A",
            4: "B", 5: "B", 6: "B",
            7: "C", 8: "C", 9: "C",
            10: "D", 11: "D", 12: "D"
        }
        next_test_code = f"{quarters[month]}-{year_suffix}"

        params = {
            "paint_status": paint_status,
            "next_test_code": next_test_code,
            "dispatch_date": dispatch_date.isoformat()
        }

        if paint_status != "Done":
             self._log_stage(cylinder_id, "Painting & Dispatch", params, "Fail")
             self.conn.commit()
             raise BusinessRuleViolation("Painting incomplete")

        with self.conn.cursor() as cur:
            cur.execute("UPDATE cylinders SET status = 'Passed', updated_at = CURRENT_TIMESTAMP WHERE cylinder_id = %s", (cylinder_id,))
        self._log_stage(cylinder_id, "Painting & Dispatch", params, "Pass")
        self.conn.commit()
        return next_test_code
