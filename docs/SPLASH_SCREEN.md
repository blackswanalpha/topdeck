# TopDeck Splash Screen

The TopDeck application features a modern, animated splash screen that provides visual feedback during application startup.

## Features

- **Animated Fade Effects**: Smooth fade-in and fade-out transitions
- **Progress Tracking**: Visual progress bar showing loading stages
- **Configurable Display**: Customizable timing and behavior
- **Branded Design**: Consistent with TopDeck's visual identity
- **Responsive Loading**: Real-time updates during initialization

## Configuration

The splash screen behavior can be configured in `config/config.json`:

```json
{
  "app": {
    "splash": {
      "enabled": true,
      "min_display_time": 2000,
      "show_progress": true,
      "fade_duration": 500
    }
  }
}
```

### Configuration Options

- **`enabled`** (boolean): Enable/disable the splash screen
- **`min_display_time`** (integer): Minimum display time in milliseconds
- **`show_progress`** (boolean): Show progress bar and loading messages
- **`fade_duration`** (integer): Fade animation duration in milliseconds

## Implementation Details

### Files

- **`src/ui/splash_screen.py`**: Main splash screen implementation
- **`src/resources/icons/splash.png`**: Splash screen background image
- **`src/resources/icons/app.png`**: Application icon
- **`src/resources/styles/main.qss`**: Splash screen styling

### Loading Stages

The splash screen shows progress through these stages:

1. **Qt Application Initialization** (10%)
2. **Dependency Checking** (20-30%)
3. **Platform Compatibility** (30%)
4. **Directory Setup** (40%)
5. **Style Loading** (50%)
6. **Main Window Creation** (70%)
7. **Event Processing Setup** (80%)
8. **Final Initialization** (90%)
9. **Ready** (100%)

### Custom Splash Screen

To use a custom splash screen image:

1. Create a 600x400 pixel PNG image
2. Save it as `src/resources/icons/splash.png`
3. Restart the application

The splash screen will automatically use the custom image if available, otherwise it will generate a default branded design.

## API Reference

### TopDeckSplashScreen Class

```python
class TopDeckSplashScreen(QSplashScreen):
    """Custom splash screen for TopDeck application."""
    
    def __init__(self, pixmap: QPixmap = None)
    def show_with_fade(self) -> None
    def hide_with_fade(self) -> None
    def update_progress(self, progress: int, message: str = "") -> None
```

### Factory Function

```python
def create_splash_screen() -> TopDeckSplashScreen:
    """Create and configure the splash screen."""
```

## Integration

The splash screen is automatically integrated into the main application startup process in `src/main.py`. The `TopDeckApplication` class handles:

- Creating and showing the splash screen
- Updating progress during initialization
- Hiding the splash screen when ready
- Proper cleanup on application exit

## Troubleshooting

### Splash Screen Not Showing

1. Check that `app.splash.enabled` is `true` in config
2. Verify PyQt6 is properly installed
3. Ensure display environment is available

### Custom Image Not Loading

1. Verify image path: `src/resources/icons/splash.png`
2. Check image format (PNG recommended)
3. Ensure image dimensions are reasonable (600x400 recommended)

### Performance Issues

1. Reduce `min_display_time` in configuration
2. Disable progress updates by setting `show_progress` to `false`
3. Reduce `fade_duration` for faster transitions

## Testing

Run the splash screen tests:

```bash
# Test splash screen functionality
python3 test_splash.py

# Test integration with main application
python3 test_splash_integration.py

# Test standalone splash screen
python3 src/ui/splash_screen.py
```
