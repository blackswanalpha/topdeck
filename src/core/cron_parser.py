"""Cron expression parser and scheduler."""

import re
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Set, Tuple
from calendar import monthrange


class CronParseError(Exception):
    """Exception raised when cron expression parsing fails."""
    pass


class CronField:
    """Represents a single cron field (minute, hour, day, month, weekday)."""
    
    def __init__(self, expression: str, min_val: int, max_val: int, field_name: str):
        """Initialize cron field.
        
        Args:
            expression: Cron field expression
            min_val: Minimum allowed value
            max_val: Maximum allowed value
            field_name: Name of the field for error messages
        """
        self.expression = expression
        self.min_val = min_val
        self.max_val = max_val
        self.field_name = field_name
        self.values: Set[int] = set()
        self._parse()
    
    def _parse(self) -> None:
        """Parse the cron field expression."""
        if self.expression == "*":
            self.values = set(range(self.min_val, self.max_val + 1))
        elif "/" in self.expression:
            self._parse_step()
        elif "-" in self.expression:
            self._parse_range()
        elif "," in self.expression:
            self._parse_list()
        else:
            # Single value
            try:
                value = int(self.expression)
                if self.min_val <= value <= self.max_val:
                    self.values.add(value)
                else:
                    raise CronParseError(f"Value {value} out of range for {self.field_name}")
            except ValueError:
                raise CronParseError(f"Invalid value '{self.expression}' for {self.field_name}")
    
    def _parse_step(self) -> None:
        """Parse step expression (e.g., */5, 0-30/5)."""
        parts = self.expression.split("/")
        if len(parts) != 2:
            raise CronParseError(f"Invalid step expression '{self.expression}' for {self.field_name}")
        
        try:
            step = int(parts[1])
            if step <= 0:
                raise CronParseError(f"Step value must be positive for {self.field_name}")
        except ValueError:
            raise CronParseError(f"Invalid step value '{parts[1]}' for {self.field_name}")
        
        if parts[0] == "*":
            start, end = self.min_val, self.max_val
        elif "-" in parts[0]:
            range_parts = parts[0].split("-")
            if len(range_parts) != 2:
                raise CronParseError(f"Invalid range in step expression for {self.field_name}")
            try:
                start, end = int(range_parts[0]), int(range_parts[1])
            except ValueError:
                raise CronParseError(f"Invalid range values in step expression for {self.field_name}")
        else:
            try:
                start = end = int(parts[0])
            except ValueError:
                raise CronParseError(f"Invalid start value in step expression for {self.field_name}")
        
        if not (self.min_val <= start <= self.max_val and self.min_val <= end <= self.max_val):
            raise CronParseError(f"Range values out of bounds for {self.field_name}")
        
        if start > end:
            raise CronParseError(f"Start value greater than end value for {self.field_name}")
        
        for value in range(start, end + 1, step):
            self.values.add(value)
    
    def _parse_range(self) -> None:
        """Parse range expression (e.g., 1-5)."""
        parts = self.expression.split("-")
        if len(parts) != 2:
            raise CronParseError(f"Invalid range expression '{self.expression}' for {self.field_name}")
        
        try:
            start, end = int(parts[0]), int(parts[1])
        except ValueError:
            raise CronParseError(f"Invalid range values '{self.expression}' for {self.field_name}")
        
        if not (self.min_val <= start <= self.max_val and self.min_val <= end <= self.max_val):
            raise CronParseError(f"Range values out of bounds for {self.field_name}")
        
        if start > end:
            raise CronParseError(f"Start value greater than end value for {self.field_name}")
        
        self.values = set(range(start, end + 1))
    
    def _parse_list(self) -> None:
        """Parse list expression (e.g., 1,3,5)."""
        parts = self.expression.split(",")
        for part in parts:
            part = part.strip()
            if "-" in part:
                # Range within list
                range_parts = part.split("-")
                if len(range_parts) != 2:
                    raise CronParseError(f"Invalid range in list for {self.field_name}")
                try:
                    start, end = int(range_parts[0]), int(range_parts[1])
                    if not (self.min_val <= start <= self.max_val and self.min_val <= end <= self.max_val):
                        raise CronParseError(f"Range values out of bounds for {self.field_name}")
                    if start > end:
                        raise CronParseError(f"Start value greater than end value for {self.field_name}")
                    self.values.update(range(start, end + 1))
                except ValueError:
                    raise CronParseError(f"Invalid range values in list for {self.field_name}")
            else:
                try:
                    value = int(part)
                    if self.min_val <= value <= self.max_val:
                        self.values.add(value)
                    else:
                        raise CronParseError(f"Value {value} out of range for {self.field_name}")
                except ValueError:
                    raise CronParseError(f"Invalid value '{part}' in list for {self.field_name}")
    
    def matches(self, value: int) -> bool:
        """Check if a value matches this field."""
        return value in self.values


class CronExpression:
    """Cron expression parser and evaluator."""
    
    def __init__(self, expression: str):
        """Initialize cron expression.
        
        Args:
            expression: Cron expression string (5 or 6 fields)
        """
        self.expression = expression.strip()
        self.fields = self.expression.split()
        
        if len(self.fields) not in [5, 6]:
            raise CronParseError(f"Cron expression must have 5 or 6 fields, got {len(self.fields)}")
        
        # Parse fields
        if len(self.fields) == 5:
            # Standard cron: minute hour day month weekday
            self.minute = CronField(self.fields[0], 0, 59, "minute")
            self.hour = CronField(self.fields[1], 0, 23, "hour")
            self.day = CronField(self.fields[2], 1, 31, "day")
            self.month = CronField(self.fields[3], 1, 12, "month")
            self.weekday = CronField(self.fields[4], 0, 6, "weekday")  # 0=Sunday
            self.second = CronField("0", 0, 59, "second")  # Default to 0
        else:
            # Extended cron: second minute hour day month weekday
            self.second = CronField(self.fields[0], 0, 59, "second")
            self.minute = CronField(self.fields[1], 0, 59, "minute")
            self.hour = CronField(self.fields[2], 0, 23, "hour")
            self.day = CronField(self.fields[3], 1, 31, "day")
            self.month = CronField(self.fields[4], 1, 12, "month")
            self.weekday = CronField(self.fields[5], 0, 6, "weekday")
    
    def matches(self, dt: datetime) -> bool:
        """Check if datetime matches this cron expression.
        
        Args:
            dt: Datetime to check
            
        Returns:
            True if datetime matches the cron expression
        """
        # Convert Sunday=0 to Monday=0 for Python's weekday()
        weekday = (dt.weekday() + 1) % 7
        
        return (
            self.second.matches(dt.second) and
            self.minute.matches(dt.minute) and
            self.hour.matches(dt.hour) and
            self.month.matches(dt.month) and
            (self.day.matches(dt.day) or self.weekday.matches(weekday))
        )
    
    def next_run_time(self, after: datetime) -> Optional[datetime]:
        """Calculate next run time after given datetime.
        
        Args:
            after: Datetime to calculate next run after
            
        Returns:
            Next run datetime or None if no future runs
        """
        # Start from the next minute to avoid immediate re-execution
        current = after.replace(second=0, microsecond=0) + timedelta(minutes=1)
        
        # Limit search to avoid infinite loops
        max_iterations = 366 * 24 * 60  # One year worth of minutes
        iterations = 0
        
        while iterations < max_iterations:
            if self.matches(current):
                return current
            
            current += timedelta(minutes=1)
            iterations += 1
        
        return None
    
    def get_next_runs(self, after: datetime, count: int = 10) -> List[datetime]:
        """Get next N run times after given datetime.

        Args:
            after: Datetime to calculate next runs after
            count: Number of next runs to return

        Returns:
            List of next run datetimes
        """
        runs = []
        current = after

        for _ in range(count):
            next_run = self.next_run_time(current)
            if next_run is None:
                break
            runs.append(next_run)
            current = next_run

        return runs

    def is_due(self, dt: datetime, last_run: Optional[datetime] = None) -> bool:
        """Check if task is due to run at given datetime.

        Args:
            dt: Datetime to check
            last_run: Last execution time (to avoid duplicate runs)

        Returns:
            True if task should run at this time
        """
        if not self.matches(dt):
            return False

        if last_run is None:
            return True

        # Ensure at least 1 minute has passed since last run
        return (dt - last_run).total_seconds() >= 60
    
    def __str__(self) -> str:
        """String representation of cron expression."""
        return self.expression
    
    def __repr__(self) -> str:
        """Detailed representation of cron expression."""
        return f"CronExpression('{self.expression}')"


def parse_cron_expression(expression: str) -> CronExpression:
    """Parse a cron expression string.
    
    Args:
        expression: Cron expression string
        
    Returns:
        Parsed CronExpression object
        
    Raises:
        CronParseError: If expression is invalid
    """
    return CronExpression(expression)


def validate_cron_expression(expression: str) -> Tuple[bool, Optional[str]]:
    """Validate a cron expression.
    
    Args:
        expression: Cron expression string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        parse_cron_expression(expression)
        return True, None
    except CronParseError as e:
        return False, str(e)


# Common cron expressions
COMMON_EXPRESSIONS = {
    "every_minute": "* * * * *",
    "every_5_minutes": "*/5 * * * *",
    "every_15_minutes": "*/15 * * * *",
    "every_30_minutes": "*/30 * * * *",
    "hourly": "0 * * * *",
    "daily": "0 0 * * *",
    "weekly": "0 0 * * 0",
    "monthly": "0 0 1 * *",
    "yearly": "0 0 1 1 *",
    "workdays": "0 9 * * 1-5",
    "weekends": "0 9 * * 0,6"
}
