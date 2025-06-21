## Wireframe Document: Linux Desktop System Monitor

### Overview
This document presents wireframe layouts for core screens in the Linux System Monitor application. Each wireframe shows placement of navigation, controls, data views, and key UI elements.

---

### 1. Main Window (Sidebar + Content Area)
```
+--------------------------------------------------------------+
| [App Menu]               |    Title Bar (Window Controls)    |
+--------------------------------------------------------------+
| Sidebar:                |                                  |
|  • Home                 |   Content Area:                   |
|  • Disk Usage           |   - Breadcrumb / Header           |
|  • Task Manager         |   - Toolbar: Refresh, Search      |
|  • Network Monitor      |   - Main Panel (varies by tab)    |
|  • Sensors              |                                  |
|  • Battery & Power      |                                  |
|  • Startup Apps         |                                  |
|  • Notes                |                                  |
|  • File Explorer        |                                  |
|  • Device Manager       |                                  |
|  • Quick Actions        |                                  |
|  • Plugins              |                                  |
+--------------------------------------------------------------+
```  

---

### 2. Home Dashboard
```
+--------------------------------------------------------------+
| [Home]                   CPU: 34%   Mem: 58%   Disk: 40%     |
+--------------------------------------------------------------+
| +---------+ +---------+ +---------+ +---------+             |
| | CPU     | | Memory  | | Disk    | | Network |             |
| | Usage   | | Usage   | | Usage   | | Usage   |             |
| +---------+ +---------+ +---------+ +---------+             |
| +----------------------+  +------------------------------+ |
| | Notes (recent)       |  | Quick Actions               | |
| | - Shopping list      |  | - Cleanup temp files        | |
| | - Meeting agenda     |  | - Backup home directory     | |
| +----------------------+  +------------------------------+ |
+--------------------------------------------------------------+
```  

---

### 3. Disk Usage
```
+--------------------------------------------------------------+
| [Disk Usage]                                              ▓█|
+--------------------------------------------------------------+
| Partition | Mount Point | Total  | Used   | Free   | % Used |  
| /dev/sda1 | /           | 100 GB | 40 GB  | 60 GB  | ████▌   |
| /dev/sda2 | /home       | 200 GB | 60 GB  | 140 GB | ███     |
| [Refresh] [Export CSV]                                      |
+--------------------------------------------------------------+
```  

---

### 4. Task Manager
```
+--------------------------------------------------------------+
| [Task Manager]  Search: [______]   [Refresh]                |
+--------------------------------------------------------------+
| PID    Name        CPU %   Mem %   Status   Actions           |
| 1050   gnome-shell 12.4    8.2     Running  [Kill] [Suspend]   |
| 2301   code        25.1    15.3    Running  [Kill] [Suspend]   |
|  345   terminal    1.2     0.7     Sleeping [Kill] [Suspend]   |
+--------------------------------------------------------------+
```  

---

### 5. Network Monitor
```
+--------------------------------------------------------------+
| [Network Monitor]  Interface: [eth0 ▼]   [Start] [Stop]      |
+--------------------------------------------------------------+
| Time →                                                    ▲|
| 100 Mbps ┤      ╭──────────────────╮                          |
|  50 Mbps ┤╭─────╯                  ╰───────╮                  |
|   0 Mbps ┼╯                                 ╰─────▶ Bandwidth |
+--------------------------------------------------------------+
```  

---

### 6. Sensors
```
+--------------------------------------------------------------+
| [Sensors]                                                 🖿|
+--------------------------------------------------------------+
| Sensor            Value     Unit   Status                     |
| CPU Temp (Core1)  55.2      °C     OK                         |
| GPU Temp          68.4      °C     Warning (Threshold=70°C)   |
| Chassis Fan 1     1200      RPM    OK                         |
| [Refresh]                                                  |
+--------------------------------------------------------------+
```  

---

### 7. Battery & Power
```
+--------------------------------------------------------------+
| [Battery & Power]   Charge: 80%  Time left: 2h 30m           |
+--------------------------------------------------------------+
| Power Profile: [Balanced ▼]  [Apply]                         |
| [Show Notifications on Low Battery] [Settings]               |
+--------------------------------------------------------------+
```  

---

### 8. Notes System
```
+--------------------------------------------------------------+
| [Notes]      [ + New Note ]  Search: [_____]  [Tags ▼]        |
+--------------------------------------------------------------+
| • Shopping List                                            📝|
|   - [ ] Milk                                              📝|
|   - [ ] Bread                                             📝|
| • Meeting Agenda                                           📝|
+--------------------------------------------------------------+
| Title: [Meeting Agenda]                                    |
| Content:                                                   |
| [Rich-text editor pane with toolbar (bold, italics, list)] |
+--------------------------------------------------------------+
```  

---

### 9. File Explorer
```
+--------------------------------------------------------------+
| [File Explorer]  Path: /home/user/Documents  [Up] [New]    |
+--------------------------------------------------------------+
| Sidebar:             | Main Pane:                          |
| • Home               | Name       | Type   | Size  | Date  |
| • Documents          | report.pdf | File   |  2 MB | Jun-1 |
| • Downloads          | project/   | Folder |   —   | Jun-5 |
| • Music              | song.mp3   | File   |  5 MB | May-20|
+--------------------------------------------------------------+
| [Preview Pane: shows snippet or image preview]               |
+--------------------------------------------------------------+
```  

---

### 10. Device Manager
```
+--------------------------------------------------------------+
| [Device Manager]    Refresh                             ⚙️|
+--------------------------------------------------------------+
| Device        | Subsystem | Driver      | Status    | Actions  |
| usb1          | usb       | usb-storage | Active    | [Reload] |
| enp3s0        | net       | e1000e      | Active    | [Disable]|
| nvme0n1       | block     | nvme        | Active    | [Unload] |
+--------------------------------------------------------------+
```  

---

### 11. Quick Actions
```
+--------------------------------------------------------------+
| [Quick Actions]        [ + New Action ]     Search: [_____]  |
+--------------------------------------------------------------+
| Name               | Command                    | Actions       |
| Clean Temp Files   | rm -rf /tmp/*              | [Edit] [Run]  |
| Backup Home        | tar -czf backup.tar.gz ~/   | [Edit] [Run]  |
| Update System      | sudo apt update && upgrade | [Edit] [Run]  |
+--------------------------------------------------------------+
| [Run Selected]   [Import Actions]   [Export Actions]         |
+--------------------------------------------------------------+
```

### 12. Plugins
```
+--------------------------------------------------------------+
| [Plugins]            [ + Install Plugin ]                  |
+--------------------------------------------------------------+
| Name                 | Version   | Enabled   | Actions       |
| CPU Temp Logger      | 1.2.0     | [x]       | [Disable]     |
| Weather Widget       | 0.9.5     | [ ]       | [Enable]      |
| Disk Health Monitor  | 2.0.1     | [x]       | [Disable]     |
+--------------------------------------------------------------+
| [Refresh List]   [Download from Repo]                       |
+--------------------------------------------------------------+
```

---

*End of Wireframe Document*

---

## UI/UX Design Document: Animations & Transitions

### 1. Design Principles
- **Consistency:** Use uniform timing, easing, and component behaviors throughout the app.  
- **Feedback:** Provide clear visual cues for user actions (clicks, hovers, loading).  
- **Performance:** Ensure all animations run at 60 fps; avoid janky transitions.  
- **Clarity:** Animations enhance understanding (state changes, progress) without distraction.

### 2. Motion Style Guide
| Aspect                     | Specification                          |
|----------------------------|----------------------------------------|
| Default Easing             | Cubic-bezier(0.4, 0.0, 0.2, 1)         |
| Quick Easing               | Cubic-bezier(0.6, 0.0, 0.8, 1)         |
| Duration - Short           | 100 ms                                 |
| Duration - Medium          | 200 ms                                 |
| Duration - Long            | 300 ms                                 |

### 3. Component Animation Patterns

The following table and subsections detail animations/transitions for each major component:

| Component          | Trigger                   | Animation Type          | Properties                               | Duration | Easing                           |
|--------------------|---------------------------|-------------------------|------------------------------------------|----------|----------------------------------|
| Sidebar Nav        | Expand/Collapse           | Width Transition        | from width=60px to 200px                 | 200 ms   | Default (0.4,0,0.2,1)            |
| Sidebar Active Bar | Tab Change                | Translation             | y-offset slide to active item           | 150 ms   | Quick (0.6,0,0.8,1)              |
| Sidebar Hover      | Icon Hover                | Opacity Fade            | from 0.6 → 1.0                           | 100 ms   | Default                          |
| Tab View Switch    | Tab Click                 | Fade + Slide            | fade out/in + x-offset ±10px            | 200 ms   | Default                          |
| Modal Panel        | Open/Close                | Slide + Fade            | slide up/down + opacity 0 → 1           | 300 ms   | Default                          |
| Button Press       | Mouse Down/Up             | Scale                   | scale 1.0 → 0.95 → 1.0                  | 200 ms   | Quick                            |
| Toggle Switch      | Toggle On/Off             | Slide + Color Fade      | knob slide + track color fade           | 150 ms   | Default                          |
| Data Table Hover   | Row Hover                 | Background Fade         | bg-color opacity 0 → 0.1                | 100 ms   | Default                          |
| Data Table Sort    | Column Header Click       | Icon Rotate             | sort icon rotate 0 → 180°                | 200 ms   | Quick                            |
| Charts (Bar)       | Initial Load / Data Update| Height Grow             | bar height 0 → target                   | 300 ms   | Default                          |
| Charts (Line)      | Initial Load              | Path Draw               | stroke-dashoffset 100% → 0%             | 400 ms   | Default                          |
| Charts (Real-time) | New Data                  | Point Fade              | point opacity 0 → 1, old fade out       | 150 ms   | Default                          |
| Notes Editor       | Toolbar Load              | Icon Fade In            | opacity 0 → 1                           | 150 ms   | Default                          |
| File Explorer      | Navigation / Expand Folder| Slide + Fade            | folder contents slide down + fade in    | 200 ms   | Default                          |
| File Preview       | Select File               | Fade + Scale            | preview panel fade + scale from 0.95    | 200 ms   | Default                          |
| Device Manager     | Action (Reload/Disable)   | Row Pulse               | row bg opacity 0 → 0.1 → 0              | 400 ms   | Quick                            |
| Quick Actions Grid | Hover / Click             | Shadow Elevation        | box-shadow grow/shrink                  | 150 ms   | Default                          |
| Plugin List        | Enable/Disable Toggle     | Toggle Animation        | switch as Toggle Switch above           | 150 ms   | Default                          |

#### 3.1 Sidebar Navigation
- **Expand/Collapse**: width transition from 60 px to 200 px over 200 ms.  
- **Active Item Indicator**: slides vertically to new item in 150 ms.  
- **Hover**: icon opacity increases from 0.6 to 1.0 in 100 ms.

#### 3.2 Tab & Content Transitions
- **Fade + Slide**: outgoing view fades out (200 ms), then new view slides in from right (+10 px offset) and fades in concurrently (200 ms).

#### 3.3 Modal & Panel Animations
- **Slide-in Panel**: panels (e.g., New Note, Settings) slide up from bottom with easing and fade in over 300 ms.  
- **Close**: reverse slide + fade.

#### 3.4 Tables & Lists
- **Row Hover**: background color fades to highlight in 100 ms.  
- **Sort Icon**: icon rotates 180° to indicate sort direction in 200 ms.

#### 3.5 Charts & Visualizations
- **Initial Load**: bars animate height, lines draw via stroke-dashanimations.  
- **Live Update**: new points fade in (150 ms) while old fade out.

#### 3.6 Forms & Controls
- **Buttons**: quick scale down/up on press (100 ms each segment).  
- **Toggles**: knob slides and track color crossfades in 150 ms.

#### 3.7 Panels & Overlays
- **Quick Actions & Plugins**: hovering cards elevates shadow over 150 ms.  
- **Plugin Install**: progress bar fills with width transition in 500 ms.

### 4. Microinteractions
 Microinteractions
- **Refresh Buttons:** rotating spinner icon appears in place of refresh icon; rotation loop at 60 rpm until data loads.  
- **File Explorer Hover:** file rows highlight with subtle background color transition (100 ms).  
- **Device Manager:** when a driver reloads, row background pulses (opacity 0→0.1→0) over 400 ms.

### 5. Accessibility Considerations
- **Reduced Motion Mode:** detect system preference (`prefers-reduced-motion`) and shorten/disable non-critical animations.  
- **High Contrast:** ensure animated elements maintain at least 4.5:1 contrast ratio.

### 6. Interaction Flow Examples

#### 6.1 Adding a New Note
1. User clicks [+ New Note] → button scales down/up (press animation).  
2. Modal panel slides up (slide-in panel) over 300 ms.  
3. Editor toolbar icons fade in (short fade) once panel is fully visible.

#### 6.2 Switching to Network Monitor
1. Sidebar active indicator slides to Network item (150 ms).  
2. Old content fades out (200 ms).  
3. New network chart view fades in (200 ms).  
4. Bars in chart grow to initial data (300 ms).

### 7. Prototyping & Tools
- **Tools:** Figma for design prototypes, Principle or After Effects for advanced motion mockups.  
- **Handoff:** Provide JSON export of timing/easing, CSS snippets for developers.

---

### 8. Style Guide

#### 8.1 Color Palette
| Token               | Hex       | Usage                                     |
|---------------------|-----------|-------------------------------------------|
| Primary Blue        | #0057D8   | Primary buttons, active sidebar items     |
| Secondary Gray      | #F5F5F5   | Backgrounds, content panels               |
| Accent Teal         | #20C997   | Highlights, success states                |
| Warning Orange      | #FD7E14   | Alerts, warnings                          |
| Error Red           | #DC3545   | Error messages, critical actions          |
| Text Dark           | #212529   | Primary text                              |
| Text Light          | #6C757D   | Secondary text                            |

#### 8.2 Typography
- **Font Family:** "Inter", sans-serif  
- **Headings:**
  - H1: 24 px, 600, Line-height 32 px  
  - H2: 20 px, 600, Line-height 28 px  
  - H3: 16 px, 500, Line-height 24 px  
- **Body Text:** 14 px, 400, Line-height 20 px  
- **Monospace:** 13 px, 400, Line-height 20 px (for code snippets)

#### 8.3 Iconography
- **Library:** Material Design Icons or Lucide (consistent stroke widths)  
- **Sizes:** 16 px for inline, 24 px for toolbar, 32 px for dashboard widgets  
- **States:** Icons have 0.8 opacity idle, 1.0 hovered, 0.6 disabled

#### 8.4 Spacing & Layout
- **Base Unit:** 8 px grid  
- **Margins/Padding:** multiples of 8 px (e.g., 16 px between cards)  
- **Container Widths:** max-content width 1200 px, auto-center

### 9. Accessibility & Internationalization
- **Keyboard Navigation:** all interactive elements reachable via Tab/Shift+Tab, with focus outline (2 px Primary Blue)  
- **ARIA Labels:** provide `aria-label` on icon-only buttons  
- **Contrast Ratios:** maintain ≥ 4.5:1 for text and UI elements  
- **Localization Support:** externalize strings to JSON; support dynamic text expansion  
- **RTL Layout:** ensure sidebar and header adapt when `dir="rtl"`

### 10. Responsive & Window Resizing
- **Minimum Window Size:** 800 × 600 px  
- **Collapsible Sidebar:** below 900 px width, switch sidebar to icon-only mode (60 px)  
- **Responsive Grids:** dashboard widgets wrap on narrow widths; use CSS flex-wrap  
- **High-DPI Support:** SVG icons and vector charts for crisp scaling

### 11. Developer Handoff
- **Design Tokens:** publish color & typography tokens via a shared JSON/CSS variables file  
- **Component Library:** deliver coded components in a Storybook for consistent implementation  
- **Animation Specs:** export timing/easing values as CSS custom properties  
- **Accessibility Checklist:** include in README and as part of PR template

---

*UI/UX Design Document Complete*

