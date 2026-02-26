"""HPGL parser module."""

import re


class HPGLParser:
    """Parse HPGL commands from PLT files."""

    def __init__(self):
        self.commands = []
        self.min_x = float('inf')
        self.max_x = float('-inf')
        self.min_y = float('inf')
        self.max_y = float('-inf')

    def parse_file(self, file_path):
        """Parse HPGL file and extract drawing commands."""
        print(f"Reading PLT file: {file_path}")

        with open(file_path, 'r') as f:
            content = f.read()

        content = content.replace('\n', '').replace('\r', '')

        pattern = r'([A-Z]{2})([^A-Z]*)'
        matches = re.findall(pattern, content)

        for cmd, params in matches:
            if cmd == 'IN':
                print("Initialize command found")
                continue
            if cmd == 'PU':
                coords = self._parse_coords(params)
                if coords:
                    self.commands.append(('MOVE', coords))
                    self._update_bounds(coords)
            elif cmd == 'PD':
                coords = self._parse_coords(params)
                if coords:
                    self.commands.append(('LINE', coords))
                    self._update_bounds(coords)

        print(f"Parsed {len(self.commands)} drawing commands")
        print(f"Bounds: X({self.min_x}, {self.max_x}), Y({self.min_y}, {self.max_y})")

        return self.commands

    def _parse_coords(self, param_str):
        """Parse coordinate pairs from parameter string."""
        param_str = param_str.replace(';', '').strip()
        if not param_str:
            return []

        numbers = re.findall(r'-?\d+', param_str)

        coords = []
        for i in range(0, len(numbers) - 1, 2):
            x = int(numbers[i])
            y = int(numbers[i + 1])
            coords.append((x, y))

        return coords

    def _update_bounds(self, coords):
        """Update bounding box with new coordinates."""
        for x, y in coords:
            self.min_x = min(self.min_x, x)
            self.max_x = max(self.max_x, x)
            self.min_y = min(self.min_y, y)
            self.max_y = max(self.max_y, y)

    def get_bounds(self):
        """Get bounding box of the drawing."""
        return (self.min_x, self.min_y, self.max_x, self.max_y)
