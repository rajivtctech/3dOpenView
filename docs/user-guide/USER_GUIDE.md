---
title: "3dOpenView — User Guide"
subtitle: "From your first 3D model to batch rendering and settings files"
---

# 3dOpenView — User Guide

*For 3dOpenView 1.0 with F3D 4.0.1. This guide assumes no knowledge of 3D files or of the F3D viewer. If they are new to you, read Part I from the beginning. If you already know F3D, skim Part I, then go to the part you need: everyday viewing in Part II, saving pictures, presets and settings files in Part III, and the reference tables and troubleshooting in Part IV.*

**Contents**

- Part I — Getting started
  1. What 3dOpenView is
  2. Before you start
  3. Installing
  4. First start: the welcome screen and the sample model
  5. The main window
  6. Moving around a model
  7. Levels, finding a setting, and help on every setting
- Part II — Everyday viewing
  8. Opening files
  9. The View panel
  10. The Look panel
  11. The Lighting & Effects panel
  12. The Data colouring panel
  13. The Animation panel
  14. The Files & Readers panel
  15. The Advanced panel
  16. Model information and the F3D log
- Part III — Going further
  17. The command bar, both ways
  18. Saving an image
  19. Batch rendering and turntables
  20. Presets
  21. Settings files
  22. Making 3dOpenView the default 3D viewer
  23. Working with the f3d program
- Part IV — Reference
  24. Troubleshooting
  25. The self-test and reporting a problem
  26. Known limitations
  27. Keyboard and mouse
  28. Supported file formats
  29. Every setting
  30. Command-line switches
  31. Built-in presets
  32. Files, settings, privacy and uninstalling
  33. Glossary
  34. Licence and credits

---

# Part I — Getting started

## 1. What 3dOpenView is

### 1.1 3D files, in one page

A **3D model** is a file that describes a shape in three dimensions. Most 3D files describe the *surface* of an object as thousands of small flat pieces, usually triangles, joined edge to edge. The corners of the triangles are called **points** (or vertices), and the triangles themselves are called **cells** (or faces, or polygons). A file may also hold colours, textures (pictures wrapped onto the surface), materials (how shiny or metallic each part is), cameras, lights and animations.

There are dozens of 3D file formats, because each kind of work grew its own:

- **3D printing** uses STL, 3MF and OBJ.
- **CAD** (mechanical design) exchanges parts as STEP and IGES, which describe exact curved surfaces, not triangles.
- **Games, animation and the web** use glTF/GLB, FBX, COLLADA (DAE) and USD.
- **3D scanning and surveying** produce *point clouds*: millions of measured points with no surface at all (PLY, LAS/LAZ, PTS, PCD and others).
- **Science and engineering simulation** produce data sets such as VTK files, where every point carries numbers: temperature, stress, velocity. These are shown by colouring the model according to the numbers.
- **Medical scanners** (CT and MRI) produce *volumes*: a stack of images that together fill a block of space.

Each program that makes these files usually opens only its own few formats. A good 3D *viewer* opens all of them, quickly, without changing them.

### 1.2 F3D and 3dOpenView

**F3D** (pronounced "fed", from *fast and minimalist 3D viewer*, f3d.app) is a free, open-source 3D viewer built on VTK, the Visualization Toolkit used in science and engineering. It opens a very wide range of formats and draws them well. F3D is deliberately minimal: its window shows the model and nothing else. Everything else, over 150 settings, is controlled by keyboard keys and by options typed on a command line, such as

    f3d --up=+Z --grid --edges --color=#3a7bd5 bracket.stl

That is powerful, but you need to know the options exist and how to spell them.

**3dOpenView** puts a full graphical program around F3D. It shows:

- the model, drawn live by F3D itself;
- every F3D setting as a labelled control, with a one-line explanation and a longer help page;
- the matching `f3d` command for whatever you have set, in a bar at the bottom of the window. The bar also works the other way round: paste an `f3d` command into it and the window takes on that state.

So you can explore F3D by clicking, and you learn its command line as you go. When you have a look you like, you can copy the command, save the settings as a file that the plain `f3d` program also reads, save pictures at any size, or render whole folders of models to pictures in one go.

### 1.3 What 3dOpenView is not

- **It is not an editor.** 3dOpenView never changes your model files. It cannot move, cut, repair or convert a model. Use a CAD program, a mesh editor (such as Blender or MeshLab) or a slicer for that.
- **It is not a measuring tool.** It shows a model's overall size and has measuring axes and a grid, but it does not measure distances between points you click.
- **It is not part of the F3D project.** 3dOpenView is a separate, independent program that uses F3D through F3D's official Python package. Problems with 3dOpenView should be reported to 3dOpenView, not to F3D.

### 1.4 Free software

3dOpenView is free software under the GNU General Public License, version 3 or later. You may use it for any purpose, study and change its source code, and share it, including changed versions under the same licence. The source code is at <https://github.com/rajivtctech/3dOpenView>. See chapter 34 for the licences of the parts it is built on.

## 2. Before you start

### 2.1 What you need

| | Windows | Linux |
|---|---|---|
| System | Windows 10 or 11, 64-bit | Any 64-bit x86 distribution with glibc 2.35 or newer: Ubuntu 22.04 or newer, Debian 12 or newer, Fedora 36 or newer, and others |
| Graphics | OpenGL 3.2 or newer (any graphics card or built-in graphics from the last ten years) | The same, through Mesa or the vendor's driver; X11 or Wayland |
| Disk space | About 450 MB | About 450 MB |
| Memory | 4 GB is enough for ordinary models; very large scans and simulations need more | The same |
| Rights | No administrator rights needed | No root rights needed |

No Python, no separate F3D and no other software is needed: 3dOpenView carries its own copy of F3D.

There is no build for macOS or for ARM processors (such as a Raspberry Pi) yet. On those, you can run 3dOpenView from its source code (section 3.4), if F3D's Python package is available for that system.

### 2.2 Safety and your files

3dOpenView is a viewer, so there is little that can go wrong, but it helps to know exactly what it touches:

- **Model files are only read, never written.** Opening, viewing, rendering and closing never change a model file.
- **Pictures** are written only where you tell it to: Save Image and Batch Render (chapters 18 and 19). Batch Render can replace pictures of the same name. Untick *Replace images that already exist* if you want to keep them.
- **Settings files** that you save are written safely: the new file is written first and only then put in place, and the previous version is kept next to it as `name.json.bak` (chapter 21).
- **Its own preferences** are kept in your user account only (chapter 32).
- **File associations** (chapter 22) change only your own user account, and *Remove* undoes them.
- **No network access.** 3dOpenView does not go online by itself, has no updates check and sends no usage data. It opens a web page only when you ask it to: the online User Guide (if this guide is not on your computer) and the problem-report page (chapter 25).

Treat 3D files from strangers as you would any other download. A viewer has to understand complicated file formats, and no file reader is perfect. Keep 3dOpenView up to date: new releases carry new versions of F3D.

### 2.3 Words used in this guide

*Click* means the left mouse button. *Right-click* means the right button. *Drag* means hold a button down while moving the mouse. Menu commands are written as **File › Open**: open the File menu and choose Open. Keys are written as `Ctrl+O`: hold Ctrl and press O. On a Mac keyboard used with Linux, Ctrl is still Ctrl.

## 3. Installing

Builds are on the project's Releases page: <https://github.com/rajivtctech/3dOpenView/releases>. Each release has two files:

| File | For |
|---|---|
| `3dOpenView-windows-x64.zip` | Windows 10 and 11, 64-bit |
| `3dOpenView-linux-x86_64.tar.gz` | Linux on 64-bit x86 PCs |

### 3.1 Windows

1. Download `3dOpenView-windows-x64.zip`.
2. Right-click the downloaded file and choose **Extract All…**. Choose a lasting place for it, such as `C:\Users\<you>\Programs` or `C:\Tools`. Do not run it from inside the zip file: Windows would show you the files, but the program would not find its parts.
3. Open the extracted `3dOpenView` folder and double-click **3dopenview.exe**.

The folder holds `3dopenview.exe` and a folder called `_internal` with everything it needs. Keep them together: copying only the `.exe` somewhere else does not work.

**"Windows protected your PC".** The first time, Windows SmartScreen may show this blue window, because the program is new and not signed with a paid code-signing certificate. Click **More info**, check that the program is `3dopenview.exe`, and click **Run anyway**. Windows remembers your choice.

**A shortcut.** The zip does not install anything, so there is no Start-menu entry until you make one. Right-click `3dopenview.exe` and choose **Pin to Start**, or **Show more options › Send to › Desktop (create shortcut)**.

**Opening 3D files by double-click** is a separate, optional step: see chapter 22.

### 3.2 Linux

1. Download `3dOpenView-linux-x86_64.tar.gz`.
2. Unpack it: in a terminal, `tar xzf 3dOpenView-linux-x86_64.tar.gz`, or right-click it in your file manager and choose *Extract*.
3. In a terminal, go into the unpacked folder and run the installer:

        cd 3dOpenView-linux-x86_64
        ./install.sh

   To also make 3dOpenView the program that opens 3D files when you double-click them, use `./install.sh --default` instead (chapter 22 explains what that changes).

The installer works for your user account only and never asks for a password. It:

- copies the program to `~/.local/share/3dopenview/app`;
- writes a small start script, `~/.local/bin/3dopenview`;
- adds **3dOpenView** to your applications menu, under *Graphics*, with its icon;
- tells your desktop which 3D file types 3dOpenView can open, so that it appears under *Open With* in your file manager.

Start it from the applications menu, or type `3dopenview` in a terminal. If the installer says that `~/.local/bin` is not on your PATH, the menu entry still works. To make the terminal command work too, log out and in again (most distributions add that folder when it exists), or add it to your PATH yourself.

You can delete the unpacked download folder afterwards. Keep `uninstall.sh` if you want an easy way to remove the program later (section 32.5).

**Running without installing.** You can also run `3dopenview/3dopenview` straight from the unpacked folder, for example from a USB stick. It works the same, but there is no menu entry and no *Open With*.

### 3.3 Checking that it works

3dOpenView has a built-in self-test that checks the program, its copy of F3D, rendering and the graphics driver in about ten seconds. Chapter 25 explains it. In short:

- Linux: `3dopenview --self-test`
- Windows: open a Command Prompt in the `3dOpenView` folder (type `cmd` in the folder's address bar and press Enter), then `3dopenview.exe --self-test report.txt`, and open `report.txt`.

The last line should read `RESULT: PASS`.

### 3.4 Running from the source code

For developers, and for systems without a ready-made build. You need Python 3.12 or newer and Git:

    git clone https://github.com/rajivtctech/3dOpenView.git
    cd 3dOpenView
    python3 -m venv .venv
    .venv/bin/pip install -e .
    .venv/bin/3dopenview

On Windows, use `.venv\Scripts\pip` and `.venv\Scripts\3dopenview`. This installs PySide6 (Qt for Python) and F3D's official Python package `f3d` from the Python Package Index.

### 3.5 Updating

Download the new release and install it the same way. On Linux, `./install.sh` replaces the old program; your preferences, presets and file associations stay. On Windows, delete the old `3dOpenView` folder and extract the new one in the same place, so that file associations (chapter 22) keep pointing at the right program. If you extract it somewhere else, register it again from **Settings › Default 3D Viewer…**.

## 4. First start: the welcome screen and the sample model

When 3dOpenView starts without a file, the welcome screen covers the 3D view:

![The welcome screen. Behind it, the settings panel and the model information are already working.](images/welcome.png)

| Button | What it does |
|---|---|
| **Open a model…** | Choose one or more model files (`Ctrl+O`, chapter 8) |
| **Open a folder of models…** | Open every model in a folder, one after the other (section 8.4) |
| **Try the sample model** | Open a small example with scientific data, see below |
| **Read the User Guide** | Open this guide |
| **Back to the model** | Only when a model is open: close the welcome screen |
| **Recent files** | The last files you opened. Click one to open it again |

You can also drop files or folders from your file manager onto the window. **Help › Welcome Screen** brings the welcome screen back at any time.

### 4.1 The sample model

**Try the sample model** opens a small wavy surface that carries several data arrays, as a simulation result would. It opens through the command bar, so it also shows what an `f3d` command looks like and what it does:

    f3d --anti-aliasing=fxaa --axis --grid --up=+Z --coloring-mode=scivis
        --coloring-array=temperature --coloring-scalar-bar --edges
        --camera-direction=-1,1,-0.8 wavy_surface.vtk

![The sample model: a surface coloured by its temperature data, with the colour key underneath and the axis widget in the corner.](images/sample.png)

Try these, one at a time, and watch the model and the command bar change:

1. Drag in the 3D view with the left mouse button: the model turns.
2. Press `G` with the mouse over the 3D view: the grid goes off, and `--grid` disappears from the command bar. Press `G` again.
3. In the settings panel, choose **Look**, then untick **Show edges**: the triangle outlines go, and so does `--edges`.
4. Choose **Data colouring**, and in **Data array** pick `velocity`: the colours now show the speed.
5. Press `Ctrl+R` (**Reset view**) to go back to the starting viewpoint.

## 5. The main window

![The main window with a model open.](images/main-window.png)

From top to bottom and left to right:

- **The menu bar**: File, View, Settings and Help. Each menu command is described where it is used. All the keyboard shortcuts are in chapter 27.
- **The toolbar**:
    - *Open* chooses files.
    - *◀ Previous* and *Next ▶* step through files when several are open (`Page Up`, `Page Down`).
    - *Level* chooses how many settings are listed: Basic, Standard or Expert (chapter 7).
    - *Up* says which direction is up in the model (section 6.4).
    - *Reset view* (`Ctrl+R`) returns the camera to its starting position.
- **The Settings panel** (left): the list of panels (View, Look, Lighting & Effects …) with the number of settings in each, a search box, and the settings of the chosen panel.
- **The 3D view** (centre): the model, drawn by F3D.
- **The command bar** (under the 3D view): the `f3d` command for what you see (chapter 17).
- **Model information** and **F3D log** (right, as two tabs): facts about the open file, and F3D's messages (chapter 16).
- **The status bar** (bottom): what just happened, for example "Opened bracket.stl", and, after start-up, the F3D version and the graphics driver in use.

**Arranging the window.** The Settings, Model information and F3D log panels are *docks*. Drag a dock's title bar to move it to another side, or out of the window as a separate small window. Double-click the title bar to put it back. Drag the border between a dock and the 3D view to resize it. Close a dock with its × button. **View › Settings**, **View › Model information** and **View › F3D log** show or hide them again. 3dOpenView remembers the window's size and arrangement.

## 6. Moving around a model

### 6.1 The mouse

| Mouse | Does |
|---|---|
| Left-drag | Turn the model (strictly: turn the camera around the point it looks at) |
| Right-drag up and down, or the mouse wheel | Zoom in and out |
| Middle-drag, or `Shift` + left-drag | Slide the view sideways and up and down (pan) |
| Middle-click | Centre the view on the point under the mouse |
| `Ctrl` + wheel, or `Ctrl` + right-drag | Zoom towards the point under the mouse |
| `Ctrl` + left-drag | Roll the view around the line of sight |

The exact list, in F3D's own words, is in chapter 27. With a laptop touchpad, a two-finger scroll zooms, and click-and-drag turns.

By default the model turns like a **turntable**: dragging sideways spins it around its up direction, and dragging up and down tips it towards or away from you, but the up direction stays up on screen. If you prefer to tumble the model freely in every direction, set **View › Mouse interaction style** to *trackball*. For flat drawings and images, *2d* allows only panning and zooming.

### 6.2 The keyboard in the 3D view

F3D has its own keys for the 3D view, for example:

- `G` grid
- `E` edges
- `X` axis widget
- `A` anti-aliasing
- `L` and `Shift+L` brighter and dimmer lights
- `Space` plays or pauses an animation
- `Return` resets the camera
- `1`, `3`, `7`, `9` front, right, top and isometric views

**Click the 3D view first**, so that it has the keyboard. Keys pressed while the cursor is in the search box or a settings field go there instead. Whatever you change with a key shows at once in the settings panel and the command bar, because 3dOpenView reads the settings back from F3D after every key. The full key list is in chapter 27. **Help › Keyboard & Mouse Shortcuts** (`Ctrl+/`) shows the same list in a window that you can print or save.

![The keyboard and mouse sheet (Help › Keyboard & Mouse Shortcuts).](images/shortcuts.png){width=60%}

Where 3dOpenView's own menus use the same key as F3D (`F1` for the User Guide, `Ctrl+Q` for Quit), the menu command wins.

### 6.3 Standard views

**View › Camera** turns the camera to look at the model from the *Front*, *Back*, *Left*, *Right*, *Top* or *Bottom*, or from an *Isometric* angle (from the front, right and above), and fits the whole model in the view. **Reset view** (`Ctrl+R`) goes back to the view the file opened with.

![The four most used views of the same part: front, right, top and isometric.](images/camera-views.png)

"Front" means: looking at the model the way F3D shows it first, which depends on the up direction (next section).

### 6.4 Which way is up

Programs disagree about which axis points up. CAD programs, 3D-printing slicers and most engineering formats treat **Z** as vertical. glTF, games and many mesh tools treat **Y** as vertical. The F3D program itself assumes Y is up for every file, so a part from a CAD program usually appears lying on its side or its back.

3dOpenView picks the up direction from the file type:

- **Z up** for most files: STL, STEP, IGES, 3MF, PLY, VTK and the other CAD, 3D-printing, scanning and science formats.
- **Y up** for formats that are Y-up by their specification or their usual exporters: glTF and GLB, USD, FBX, VRM, VRML and X3D, COLLADA (DAE), and OBJ.

If a model still lies on its side or stands on its head, change the **Up** box in the toolbar. The grid, the lighting, the axis widget, the standard views and the turntable all follow it. The choice also appears in the command bar as `--up=+Z` and so on. A change of up direction reopens the file with F3D's starting camera for that direction.

![The same STL part with Y up (left) and Z up (right).](images/up-direction.png)

## 7. Levels, finding a setting, and help on every setting

### 7.1 The three levels

F3D has more than 150 settings. Most people need a dozen, so 3dOpenView shows them in three levels. Choose the level in the toolbar or under **View › Level**:

| Level | Shows | For |
|---|---|---|
| **Basic** | 11 settings: up direction, axis widget, file name, grid, edges, background and model colour, light brightness, anti-aliasing, the file to open, and saving an image | Looking at models |
| **Standard** | 68 settings: Basic plus materials, lighting, effects, data colouring, animation, multiple files, settings files | Regular use, presentation pictures, simulation results |
| **Expert** | All 151 settings: Standard plus exact camera placement, textures, every on-screen element, readers and plugins, video, testing and raw engine options | People who know F3D, or need one particular option |

A setting that you changed keeps working when you switch to a lower level that hides it. The level only changes what is listed. The panel list shows how many settings each panel has at the chosen level.

![The View panel at the Basic level.](images/panel-basic.png){width=42%}

### 7.2 Anatomy of a setting

Each setting is one row:

- **Its name**, in bold. A **•** after the name means it is not at its starting value.
- **Its control**: a tick box, a list, a number box, a colour button, or a text field.
- **↺** puts the setting back to the value 3dOpenView starts with. It is greyed out while the setting is already there.
- **?** opens the setting's help page (section 7.4).
- **A one-line explanation**, in grey.
- **A grey footer** with the setting's spelling on F3D's command line (such as `--grid`), and notes:
    - *live*: a command-line setting that 3dOpenView also applies to the view at once. Settings with no note also act at once: those are F3D's engine options.
    - *command only — used by …*: the setting goes into the `f3d` command, and matters where the footer says. For example, *Save Image* uses the image size. Settings that only the `f3d` program uses, such as video recording, do nothing in 3dOpenView's own view.
    - *reloads the file*: F3D applies this setting only while it reads a file, so 3dOpenView reads the file again, keeping your camera.
    - *not available: this F3D build has no … module*: the setting needs an optional part of F3D that this build does not have (ray tracing).

Hovering over a row shows the explanation as a tooltip too.

### 7.3 Finding a setting

Type in **Find a setting…** above the panel list. Every panel then shows only the settings whose name, explanation, engine name or command-line spelling contains what you typed, at the current level. For example, `grid` finds the grid settings and the measuring axes, and `--up` finds the up direction. The panel list shows how many matches each panel has. If a setting you expect is missing, raise the level to Expert. Clear the box (the small × at its right) to see everything again.

![Searching for "grid" at the Standard level.](images/search.png){width=42%}

### 7.4 The help page of a setting

The **?** button opens a page with:

- a longer explanation (for every Basic setting, and many others);
- a table with the setting's command-line spelling, its engine option name (and how to set it with `-D`), its type, allowed choices or range, its default, when it takes effect, and its level;
- F3D's own description of the option, from the F3D documentation.

![The help page of Up direction.](images/help-dialog.png){width=70%}

# Part II — Everyday viewing

## 8. Opening files

### 8.1 Ways to open

- **File › Open…** (`Ctrl+O`, or *Open* in the toolbar) chooses one or more files. The file type filter lists the common 3D formats; choose *All files* to see everything.
- **File › Open Folder…** opens every model in a folder (section 8.4).
- **File › Open Recent** lists the last ten files.
- **Drag and drop** files or folders from your file manager onto the window.
- **The command line**: `3dopenview model.stl`, or several files and folders (chapter 30).
- **Double-click** in your file manager, once 3dOpenView is set up as the viewer (chapter 22).
- **Paste an `f3d` command** with a file name into the command bar (chapter 17).

While F3D reads a file, the cursor shows that the program is busy and the status bar says "Opening …". Small files open almost at once. A large scan or simulation can take a while, and the window does not respond until F3D has finished reading it (chapter 26).

### 8.2 Which formats

3dOpenView opens what its copy of F3D opens: 59 readers covering 74 file extensions, including STL, OBJ, PLY, 3MF, glTF/GLB, STEP, IGES, BREP, FBX, COLLADA, 3DS, Alembic, IFC (buildings), Draco, VTK files of every kind, point clouds (LAS/LAZ, PCD, PTX, PTS and others), Gaussian splats, Exodus II, NetCDF and medical images. The full list, with the reader for each extension, is in chapter 28, and **Help › Supported File Formats** shows it inside the program.

F3D chooses the reader from the file's extension and, where it can, by checking the file's content. If a file has the wrong extension, set **Files & Readers › Force a reader** (section 14.2).

### 8.3 Reload and watching a file

**File › Reload** (`F5`) reads the open file again, for example after you have exported a new version from your CAD program. Your camera position is kept.

To do this automatically, tick **Files & Readers › Reload when the file changes**: whenever another program saves the file, 3dOpenView reloads it. This is useful next to a CAD program or a script that writes the model.

### 8.4 Several files

When you open several files, or a folder, 3dOpenView makes a list of them and shows the first. **Next ▶** (`Page Down`) and **◀ Previous** (`Page Up`) step through the list, wrapping round at the ends. The window title shows the position, such as `bracket.stl (2/14) — 3dOpenView`.

**Files & Readers › Several files: show** changes how the list is used:

| Choice | Shows |
|---|---|
| *single* | One file at a time (the default) |
| *all* | Every file together in one scene, for example the parts of an assembly exported as separate files |
| *dir* | One folder at a time: all the files in the same folder together |

*Group files by pattern* (Expert) groups files whose names match a regular expression, so that `part1.stl` and `part2.stl` can be shown together. *Include sub-folders* also opens files in sub-folders of an opened folder. *Skip empty files* skips files that show nothing. *Largest file to open* refuses files bigger than a given size, in MiB.

When a folder is opened, only files with an extension that F3D knows are taken. Files that you choose one by one are always tried.

### 8.5 When a file shows nothing

If F3D could read the file but found nothing to draw, the status bar says so, and *Model information* shows zero parts or points. Some reasons:

- The file is empty, or holds only things F3D does not draw, such as a CAD file with only sketches or an animation file with only bones.
- The extension is wrong: try **Force a reader**.
- The model is very far from the origin or very small: press `Ctrl+R`, or look at *Size (bounds)* in Model information.

If F3D cannot read the file at all, a message shows F3D's explanation. Set **F3D log › Show** to *debug* and open the file again to see everything F3D reports (chapter 16).

## 9. The View panel

![The View panel at the Standard level.](images/panel-view.png){width=42%}

The View panel holds everything about the camera, the information drawn over the model, and the window. Every setting is in chapter 29; this chapter explains what each group is for.

**Camera & navigation.** *Up direction* (section 6.4). *Mouse interaction style* and *Invert mouse-wheel zoom* change how the mouse works (section 6.1). *Orthographic projection* removes perspective, so that parallel edges stay parallel and sizes do not shrink with distance, as in an engineering drawing. It is the right choice for checking that faces are flat and aligned. *Camera from the file* (Expert) looks through a camera stored in the file, if it has any (glTF and FBX files often do).

**Camera placement** (Expert). Place the camera exactly: its position, the point it looks at, which way is up on screen, its field of view, and its direction. *Camera zoom factor* zooms relative to the automatic fit, and *azimuth* and *elevation* turn it around the model by a number of degrees. These are the settings to use when you need the same viewpoint every time, for example for pictures of a series of parts. 3dOpenView applies them as soon as you type them, and they are part of the `f3d` command. Moving the camera with the mouse does not change them: they describe the starting camera.

**On-screen information.** The *axis widget* is the small X/Y/Z compass in the corner. *Show file name* writes the file name at the top. *Show model information* overlays the number of points and cells, the data arrays and the size. *Show parts tree* is a list of the model's parts with tick boxes to hide and show each one, useful for assemblies. *Frames per second* is a speed check. *Notifications* shows a short message when a setting changes. The *keyboard cheat sheet* lists F3D's keys over the view. Expert adds the axis colours, F3D's own console, the loading progress bar and F3D's drop zone.

**On-screen text.** Colour, size, backdrop and font of the text drawn in the view. To show file names in Hindi, Chinese or another script, choose a *Font file* that has those characters.

**Window.** *Image / window size* is the default size for saved images and for the plain `f3d` program's window. *Window position* applies only to the `f3d` program. *Follow Windows display scaling* applies to the `f3d` program on Windows.

## 10. The Look panel

![The Look panel at the Standard level.](images/panel-look.png){width=42%}

**Grid.** A floor grid under the model, which helps to judge size and orientation. F3D picks the size of the squares to suit the model, and the *Model information* tab and the log tell you what it chose. Set *Grid square size* to a round number in your model's units (for example 10 for 10 mm squares) to read sizes off it. *Grid reflection* makes the floor reflect the model like polished stone. *Grid at origin* puts the grid at the true origin (0, 0, 0) instead of under the model. *Measuring axes* draws labelled axes with tick marks around the model, the quickest way to read its dimensions.

**Display.** *Show edges* outlines every face: useful to see how a model is built and how fine its mesh is. *Edge line width* and *Point size* set thickness in pixels. *Back faces* hides the inside surfaces of faces, which can reveal faces that point the wrong way. *Show skeleton* shows the bones of an animated character. *Background colour* is the colour behind the model.

**Surface.** *Model colour* paints the whole model in one colour, replacing its own colours: useful for STL files, which have no colour, and for pictures in a house colour. *Model opacity* makes the model see-through. For the best result with it, set *Transparency method* in Lighting & Effects as well. *Flat colour (no shading)* switches off lighting on the model.

**Material.** *Metallic* and *Roughness* set how the surface reflects light, in the physically-based way that modern rendering uses: metallic 0 is plastic or paint, 1 is bare metal; roughness 0 is a mirror, 1 is matt. A light grey colour with metallic 1 and roughness 0.3 looks like machined aluminium. *Refractive index* and *Glow colour* are for experts.

**Textures** (Expert). Replace or add the pictures that colour the surface, set its material properties and add fine detail (normal maps). A *matcap* image shades the whole model from one picture of a lit sphere, a popular way to show sculpted shapes. These settings mostly matter for game and film assets.

**Points & normals.** *Point style* draws the points of a point cloud as spheres, discs or Gaussian splats instead of single pixels, often much easier to read. For 3D Gaussian-splat files (`.splat`, `.spz` and some `.ply` files), choose *gaussian*. *Show normals* draws an arrow from each vertex in the direction its surface faces. Arrows pointing into the model reveal faces that are the wrong way round, which matters for 3D printing.

## 11. The Lighting & Effects panel

![The Lighting & Effects panel at the Standard level.](images/panel-lighting.png){width=42%}

**Lighting.** *Light brightness* makes every light brighter or dimmer (`L` and `Shift+L` in the 3D view). By default F3D lights the model with a light kit that suits most models.

An **environment image** (HDRI) is a panoramic photograph of a real place, such as a studio, a street or a forest, that stores real light levels. With *Light from environment* on, F3D lights the model from that picture, with realistic reflections: the most convincing way to show shiny materials. *Show environment as sky* shows the picture behind the model, sharp or blurred. Free HDRI images can be found at Poly Haven (polyhaven.com) and similar sites. `.hdr` and `.exr` files give the best result. Turn on *Tone mapping* with HDRI lighting.

**Effects.**

- *Smooth edges (anti-aliasing)* removes the stair-step look of slanted edges. *fxaa* is fast and good, *taa* is smoother when the view is still, and *ssaa* is the best quality but the slowest. 3dOpenView starts with *fxaa*.
- *Contact shadows (ambient occlusion)* darkens corners and crevices, so that shapes read better.
- *Tone mapping* maps very bright colours into what the screen can show.
- *Transparency method* (Expert) chooses how see-through surfaces are drawn: depth peeling (*ddp*) for correct transparency, sorting for Gaussian splats.
- *Show depth image* shows distance as grey.
- *Final shader* applies your own GLSL effect to the picture.

**Ray tracing** (Expert) renders photo-realistic pictures with OSPRay. The standard 3dOpenView build's F3D does not include ray tracing, so these three settings show *not available*.

## 12. The Data colouring panel

![The Data colouring panel at the Standard level.](images/panel-coloring.png){width=42%}

Simulation results, scans and scientific data sets often carry numbers on every point or cell: temperature, pressure, stress, velocity, a part number. **Data colouring** paints the model by those numbers using a colour map. *Model information* lists the arrays that the open file has (chapter 16).

**Colouring.**

- *Colour by* chooses where the colours come from:
    - *material* uses the file's own colours (the default);
    - *scivis* colours by a data array, through the colour map;
    - *direct* takes the array's values as colours, for files that store a colour per point.
- *Data array* chooses which array. The list offers the open file's arrays.
- *Data on points or cells* (Expert) picks between arrays of the same name.
- For an array with several components, such as velocity with X, Y and Z, the colour normally shows the length (magnitude). *Data component* (Expert) picks one component instead. `Y` and `Shift+Y` in the 3D view step through arrays and components.
- *Colour range* fixes the values at the two ends of the colour map, so that pictures of several results use the same scale. Leave it empty for the array's own range.
- *Colour key* shows the bar that says which colour means which value.

**Colour map.** *Colour map* is the sequence of colours: F3D's default runs from black through red and yellow to white. *Colour map file* (Expert) loads one from an image or a named preset, for the `f3d` program. *Colour steps* (Expert) uses a fixed number of bands instead of a smooth gradient, which makes values easier to read off.

**Volumes.** Medical scans (CT and MRI) and other 3D images fill a block of space instead of describing a surface. *Volume rendering* shows them as a translucent cloud whose density follows the values. *Invert volume opacity* (Expert) makes low values solid instead of high values. The *opacity map* (Expert) sets how see-through each value is.

**Example.** Open the sample model (chapter 4): it is already coloured by `temperature`. Change *Data array* to `velocity`, at the Expert level set *Colour steps* to 8, then set *Colour range* to `0,1` and watch the key change.

![The sample model coloured by its temperature array, with the colour key.](images/scivis.png){width=55%}

## 13. The Animation panel

![The Animation panel at the Standard level.](images/panel-animation.png){width=42%}

Many glTF, FBX and Alembic files, and some simulation series, contain animation. Press `Space` in the 3D view to play and pause it.

- *Play animation on open* starts it as soon as the file loads.
- *Animations to play* chooses which of the file's animations are loaded, by number from 0. A negative number loads all of them. Model information lists the animations and their time span.
- *Animation speed* slows it down, speeds it up, or with a negative number plays it backwards.
- *Start at time* opens the file at a given moment, in seconds: useful for a picture of one moment of a simulation.
- *Animation progress bar* shows a bar that you can click to jump in time; *advanced* adds a time read-out.
- *Refresh rate* (Expert) is how often animation and file watching update per second. It does not limit how fast the view is drawn.

## 14. The Files & Readers panel

![The Files & Readers panel at the Standard level.](images/panel-files.png){width=42%}

### 14.1 Opening files

*File to open* is how a pasted command names its files. The other settings here control how several files are shown (section 8.4) and *Reload when the file changes* (section 8.3).

### 14.2 Readers & plugins

- *Force a reader* (Expert) reads files with one chosen reader whatever their extension, for example a mesh saved as `.dat`. The list offers every reader in this build. *Trust the file extension* skips F3D's content check.
- *List readers* shows the readers (the same as **Help › Supported File Formats**).
- *Plugins to load*, *Plugin folder* and *Find plugins* are for F3D builds with extra plugins. The standard 3dOpenView build already includes its plugins: native, alembic, assimp, draco, hdf, occt, pdal and webifc.

### 14.3 Settings files

These settings name settings files and state files for the `f3d` program. In 3dOpenView itself, use the **Settings** menu (chapter 21).

### 14.4 Saving images and video

*Save image* (`--output`) and *Transparent background* write a picture when the `f3d` program runs the command. In 3dOpenView, use **File › Save Image** (chapter 18), which takes its size from *Image / window size* unless you choose another.

*Screenshot file name* sets the name pattern for screenshots taken with `F12` in the `f3d` program. *Save video* and the video settings record an animation to a video file when the `f3d` program runs. 3dOpenView does not record video itself.

## 15. The Advanced panel

![The Advanced panel at the Expert level.](images/panel-advanced.png){width=42%}

**Information.** The F3D command-line help, the F3D version and features, the list of key bindings and the list of graphics back ends, each shown in a window. These are also in the Help menu. *Log detail* sets how much F3D writes to the log (the same as the box in the F3D log tab). *Load only, don't draw* is for the `f3d` program.

**Engine.**

- *Graphics back end* forces a graphics system for the `f3d` program: EGL or OSMesa draw without a screen, for servers.
- *Set any option by name* (`-D name=value`) and *Reset an option by name* (`-R name`) set or reset any F3D engine option by its internal name, including reader options that have no control of their own. They are used in pasted commands and settings files, so their rows show *for pasted commands*.
- *Command script* runs a file of F3D commands after loading, in the `f3d` program.

**Testing.** Compare a rendering with a reference picture, and record or replay mouse and keyboard actions. These are F3D's tools for automated testing, used by the `f3d` program.

## 16. Model information and the F3D log

### 16.1 Model information

![The Model information tab for the bracket.](images/model-info.png){width=35%}

The **Model information** tab describes the open file:

| Line | Means |
|---|---|
| File | The file's name and size |
| Read by | Which F3D reader read it |
| Points, Cells | How many points (corners) and cells (faces, lines or points) the model has |
| Parts | How many separate parts F3D made |
| Size (bounds) | The smallest box around the model, as ranges of X, Y and Z, in the file's units |
| Animations | The file's animations and their time span |
| Cameras in file | Cameras stored in the file (see *Camera from the file*) |
| Data arrays | For files with data: each array's name, whether it is on points or cells, its type, number of components and range of values |
| Parts tree | The structure of the scene |

*Size (bounds)* is the quickest way to check units. A part 120 units long is probably in millimetres, and the same part 4.72 long is in inches. STL files do not record their units.

### 16.2 The F3D log

![The F3D log at the debug level after opening the bracket.](images/log.png){width=35%}

The **F3D log** tab shows F3D's own messages. **Show** chooses how much: *debug* (everything), *info* (the default), *warning*, *error* or *quiet*. When a file opens normally, F3D says little at the *info* level. Choose *debug* and reload (`F5`) to see what F3D did: which reader it used, what it found, where it put the camera and the grid. **Clear** empties the log. Warnings and errors are worth reading when a file looks wrong.

# Part III — Going further

## 17. The command bar, both ways

### 17.1 Reading the command

The bar under the 3D view always shows an `f3d` command that reproduces what you see:

![The command bar.](images/command-bar.png)

It lists only the settings that differ from F3D's own defaults, plus the file. F3D's defaults are not quite 3dOpenView's starting values: 3dOpenView starts with the axis widget, the grid and FXAA anti-aliasing on, and the up direction set for the file type. That is why even a freshly opened file shows a few options.

**Copy** copies the command. Paste it into a terminal where the F3D program is installed, and F3D opens the file looking the same (chapter 23). Paste it into a note, and you have a record of the exact view.

### 17.2 Loading a command

The command bar also works the other way round. Click in it, change it or paste a whole `f3d` command, and press **Enter** (or click **Apply**). While you are editing, the bar is outlined and the **Apply** and **Revert** buttons appear. **Esc** or **Revert** puts back the command for the current view.

![Editing the command bar: Apply and Revert appear.](images/command-bar-edited.png)

A loaded command describes the *complete* state, exactly as the `f3d` program would understand it:

- Every setting the command does not mention goes back to F3D's own default.
- That includes the up direction: a command without `--up` shows the model Y-up, as the `f3d` program would.
- File names in the command are opened. A file name without a folder is looked for in the folder 3dOpenView was started from, then next to the open file.
- Short spellings (`-g` for `--grid`), `-D name=value`, `-R name` and quoting with `'…'` or `"…"` are understood.
- Anything that cannot be used is listed in a message, and the rest of the command is still applied. Nothing is dropped silently.
- Commands that only *show information*, such as `--help` or `--list-readers`, are not settings: use the Help menu for those.

This makes the command bar a quick way to share a view: send someone the command, and they paste it into 3dOpenView or run it with `f3d`.

## 18. Saving an image

**File › Save Image…** (`Ctrl+E`) saves the 3D view as a PNG picture:

![The Save Image dialog.](images/save-image.png){width=65%}

- **Save as**: the picture's file. It starts in your Pictures folder, in `3dOpenView`, with the model's name. **Browse…** chooses another place. 3dOpenView remembers the folder.
- **Size**: width and height in pixels, from 16 to 16384. **Sizes…** offers *Same as the view* and common sizes: 1280 × 720, 1920 × 1080 (Full HD), 3840 × 2160 (4K), 1080 × 1080 (square, for social media), 2048 × 2048, 800 × 600 and 256 × 256. A picture for a printed A4 page at 300 dots per inch needs about 2480 × 3508 pixels.
- **Camera**: *Current camera* saves exactly what you see, re-shaped to the chosen size. *Front*, *Back*, *Left*, *Right*, *Top*, *Bottom* and *Isometric* turn the camera to that side and fit the whole model.
- **Transparent background**: only the model is drawn, and the rest of the picture is see-through, ready to place on a slide or a page of any colour.

![A transparent picture, shown over a chequerboard to make the transparency visible.](images/transparent.png){width=55%}

The picture is made in the background by a separate copy of F3D, so 3dOpenView stays usable. When it is done, the status bar says "Saved …". The picture uses everything you have set (colours, lighting, effects, grid, text), except that 3dOpenView's own windows are of course not in it.

## 19. Batch rendering and turntables

**File › Batch Render…** (`Ctrl+B`) makes pictures of many models at once, all with the current look: a catalogue of parts, thumbnails for a website, or a check of a whole folder of exports.

![The Batch Render window after a run.](images/batch.png){width=75%}

1. **Add models.**
    - *Add Files…* and *Add Folder…* add models. Tick *Include subfolders* before adding a folder to include its sub-folders.
    - *Add Open Files* adds the files open in the main window.
    - *Remove* takes out the selected lines, and *Clear* empties the list.
2. **Save images in**: the folder for the pictures; by default `3dOpenView` in your Pictures folder. Each picture is named after its model: `bracket.stl` becomes `bracket.png`. Two models with the same name get `_2`, `_3` and so on.
3. **Size** and **Camera**, as for Save Image. A batch uses one of the standard views for every model, because each model needs its own fit. *Isometric* is usually the best choice for a catalogue.
4. **Up**: *each file's own* follows the file type (section 6.4), or force one up direction for every file.
5. **Turntable**: instead of one picture per model, make a series of pictures around the model, by default 36 (one every 10°). They are named `bracket_000.png`, `bracket_001.png` and so on, ready to make an animated GIF or a video (for example with FFmpeg: `ffmpeg -framerate 12 -i bracket_%03d.png bracket.mp4`).
6. **Transparent background**, as for Save Image.
7. **Replace images that already exist**: untick it to skip models that already have a picture, for example to continue a batch that you stopped.
8. Click **Start**.

The progress bar and the list underneath show each model as it is done: ✓ done, – skipped, ✗ failed with the reason. **Cancel** stops the run; no half-written picture is left behind. **Open Folder** opens the pictures folder. You can keep working in the main window while a batch runs. Changing the look there does not affect a batch already running.

![The five pictures made by the batch above.](images/batch-results.png)

![Eight pictures of a turntable around the bracket.](images/turntable.png)

The turntable turns around the model's up axis, the way a real turntable would, whatever camera view you chose.

## 20. Presets

A **preset** is a named look: colours, display, lighting and effects, but not the camera, the up direction or the file. Presets are in **Settings › Presets**.

![The same part with no preset and with the three built-in presets.](images/presets.png)

3dOpenView comes with three:

- **CAD review**: edges, orthographic projection, contact shadows, grid and axes, for checking designs.
- **3D-print check**: a bright orange plastic look with measuring axes and hidden back faces, which shows sizes and wrongly oriented faces.
- **Presentation**: a light background, best-quality anti-aliasing, contact shadows and tone mapping, for pictures.

Their exact contents are in chapter 31.

**Choosing a preset** replaces the whole look: every look setting goes back to F3D's default, and the preset's settings are applied. The camera, the up direction, the file and other model-specific settings stay as they are.

**Your own presets.** Set the look you want, then choose **Settings › Presets › Save Current as Preset…** and give it a name. It saves every look setting that differs from F3D's defaults. A preset of yours with the same name as a built-in one replaces it in the menu. **Delete Preset** removes one of yours. **Open Presets Folder** shows where they are kept (section 32.2).

A preset is an ordinary F3D settings file with one block (chapter 21), so it also works with the `f3d` program: `f3d --config="path/to/My look.json" model.stl`.

## 21. Settings files

### 21.1 What a settings file is

F3D reads settings from **configuration files**: small JSON text files that list options, the same options as on the command line, without the leading `--`. A file is a list of **blocks**. Each block can apply to all files, or only to files whose names match a pattern, so that one settings file can, for example, show glTF files Y-up and STL files with edges and an orange colour:

    [
      { "options": { "grid": true, "axis": true, "anti-aliasing": "fxaa" } },
      { "match-type": "glob", "match": "*.gl{tf,b}",
        "options": { "up": "+Y", "edges": false } },
      { "match": ".*\\.stl", "options": { "edges": true, "color": "#e0a030" } }
    ]

Blocks are read in order, and a later block wins over an earlier one. A match is a regular expression unless `"match-type"` says `glob` (wildcards such as `*.stl`) or `exact` (one file). F3D also allows engine option names (such as `"render.grid.enable"`) and a `!` in front of a name to make the option win over the command line. A block can also hold `"bindings"`: your own keys for F3D commands.

### 21.2 The Settings menu

| Command | Does |
|---|---|
| **Load Settings File…** (`Ctrl+L`) | Apply a settings file to the view, as `f3d --config=<file>` would: F3D's defaults, then every block that matches the open file. The up direction is kept unless the file sets one. Options that F3D does not know are listed |
| **Save Settings File…** (`Ctrl+Shift+S`) | Save every setting that differs from F3D's defaults as a one-block settings file |
| **Edit Settings File…** | Open the settings-file editor (next section) |
| **Where f3d Looks for Settings…** | Show where the `f3d` program looks for its own settings files (section 21.4) |
| **Reset All Settings** | Back to how 3dOpenView starts: F3D's defaults plus the axis widget, grid and FXAA, with the up direction for the file type |
| **Presets** | Chapter 20 |
| **Default 3D Viewer…** | Chapter 22 |

When a file is saved over an existing one, the old version is kept as `name.json.bak`.

### 21.3 The settings-file editor

![The settings-file editor with three blocks.](images/config-editor.png){width=80%}

- **Open…**, **Save** and **Save As…** work on the file. The title shows the file name and a • when there are unsaved changes.
- **Apply to view** shows the open model with this file's settings, as `f3d --config=<this file>` would.
- **Blocks**, on the left: *Add*, *Remove*, and ▲ ▼ to change the order (later blocks win).
- **Applies to**: *all files*, or files matching a regular expression, a wildcard pattern, or one exact file. The line underneath says whether the block applies to the open file.
- **Options** tab: one option per row: its name (as on the command line without `--`, or an engine name) and its value. Write values as on the command line: `true`, `false`, numbers, colours such as `#e0a030`, lists such as `0,0,1`. A name that F3D does not know turns red. *Add current settings* adds every setting that differs from F3D's defaults.
- **Key bindings** tab: a key (such as `Ctrl+Shift+O`) and the F3D command or commands it runs (such as `toggle ui.axis`).

### 21.4 Where the f3d program looks for settings

![Where the f3d program looks for its settings files.](images/config-locations.png){width=70%}

The `f3d` program reads settings files from several standard places, in order, with later ones winning. This window lists them for your system, marks the ones that exist, and can apply or edit them. 3dOpenView itself does not read these files at start-up, so the view in 3dOpenView is not affected by them unless you load one. That way 3dOpenView always starts the same, and the command bar always shows the complete state.

On Linux, your own file is `~/.config/f3d/config.json`; on Windows, `%APPDATA%\f3d\config.json`. Add `--no-config` to an `f3d` command to run it without any settings file.

## 22. Making 3dOpenView the default 3D viewer

You can have your file manager open 3D files with 3dOpenView when you double-click them. This changes only your own user account and needs no administrator rights. Open **Settings › Default 3D Viewer…**.

![The Default 3D Viewer window on Linux.](images/default-viewer.png){width=80%}

The window lists every 3D file type that this build of F3D can open. Picture formats, which are better opened by a picture viewer, and extensions too general to claim (such as `.bin`) are left out. Tick the types you want, or use *Tick All* and *Untick All*.

### 22.1 On Linux

The **Now** column says how your system knows each type:

- *known 3D type*: the system already knows it as a 3D format;
- *not known yet*: 3dOpenView will teach the system this type;
- *used for …*: the system uses this extension for something else. For example, `.3ds` is also a Nintendo 3DS game file, and `.abc` is also ABC music notation. These are unticked. Tick them only if you never open those other files.

`.obj` is the exception: the system calls `.obj` an old TGIF drawing, but almost every `.obj` file today is a Wavefront 3D model, so it is ticked. **Opens with now** shows the program that opens each type at present.

- **Make 3dOpenView the Default** registers 3dOpenView for the ticked types and makes it the program that opens them.
- **Only Offer It (Open With)** registers it, so that it appears under *Open With* in the file manager's right-click menu, without changing what opens on double-click.
- **Remove** takes all of this away again, including the default choices it made.

The installer's `./install.sh` does *Only Offer It*, and `./install.sh --default` does *Make Default*, for the types that are ticked when the window opens.

If your file manager still opens files with the old program, close all its windows and open it again. On some desktops, you need to log out and in.

### 22.2 On Windows

Windows 10 and 11 do not allow a program to make itself the default without asking you. So 3dOpenView does what Windows allows, and then takes you to the right place:

- **Register and Open Windows Settings** registers 3dOpenView for the ticked types for your account. It then opens **Settings › Apps › Default apps** at *3dOpenView*. There, Windows lists each file type with the program that opens it now. Click a type whose program is not yet 3dOpenView and choose **3dOpenView**. Types that no other program claims may already show 3dOpenView.
- **Register Only** registers it without opening Settings. 3dOpenView then appears under **Open with** when you right-click a 3D file. **Open with › Choose another app**, with *Always use this app* ticked, also makes it the default for that type.
- **Remove** takes the registration away. Your preferences in 3dOpenView are kept.

Registration records where `3dopenview.exe` is. If you move the `3dOpenView` folder, register it again.

## 23. Working with the f3d program

3dOpenView and the plain `f3d` program fit together:

- **Explore in 3dOpenView, automate with f3d.** Find a look by clicking, copy the command (chapter 17), and use it in scripts, for example to render a picture on a server with `f3d … --output=part.png --resolution=1920,1080`.
- **One settings file for both.** Save the look as a settings file or preset (chapters 20 and 21) and use it with `f3d --config=file.json`. Put it in F3D's own settings place (section 21.4) to make it the `f3d` program's default.
- **Commands from the F3D documentation** and from forums can be pasted straight into the command bar to see what they do.
- **Command-only settings** (section 7.2) are for the `f3d` program: window position, video output, state files, test recording. 3dOpenView puts them in the command so that `f3d` does them.

The `f3d` program is not needed for anything in 3dOpenView. Install it from f3d.app if you want it.

# Part IV — Reference

## 24. Troubleshooting

### 24.1 "3D view unavailable" or the 3D view stays empty

3dOpenView needs OpenGL 3.2 or newer. This message means the graphics driver did not provide it.

- **Windows**: install the graphics driver from the maker of your graphics card or computer (Intel, AMD, NVIDIA), not only the one Windows Update installed. In a virtual machine, enable 3D acceleration in the virtual machine's settings.
- **Linux**: make sure Mesa is installed (`libgl1-mesa-dri` and `libegl1` on Debian and Ubuntu). For NVIDIA cards, the vendor driver also works. Over remote desktop or SSH, OpenGL is often not available.

Run the self-test (chapter 25): its *main window* line shows the OpenGL version and the driver.

### 24.2 It does not start on Linux

Start it from a terminal (`3dopenview`) to see the message. A message about the Qt platform plugin "xcb" means that some X11 libraries are missing. They are present on every desktop installation but may be missing on minimal ones. On Debian and Ubuntu, install them with:

    sudo apt install libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 \
      libxcb-render-util0 libxcb-image0 libxkbcommon-x11-0 libegl1 libgl1

A message about `GLIBC` means the distribution is too old (glibc 2.35 or newer is needed): run from source instead (section 3.4).

### 24.3 Wayland and X11

3dOpenView works on both. On Wayland it uses Wayland directly; on X11, X11. If you see drawing problems on Wayland, try X11 for comparison by starting it with `QT_QPA_PLATFORM=xcb 3dopenview`.

### 24.4 Windows SmartScreen blocks it

See section 3.1: **More info › Run anyway**. Releases are not code-signed.

### 24.5 The model lies on its side or upside down

Change **Up** in the toolbar (section 6.4). If you often open files from a program with an unusual convention, save a settings file with a block for that file type (chapter 21).

### 24.6 The model is black, too dark or washed out

- Press `Ctrl+R`, or check *Light brightness* (Lighting & Effects).
- Faces that point the wrong way can look black: tick *Show normals* (Look) to check.
- With an environment image, turn on *Tone mapping*.
- *Flat colour (no shading)* or a *Model colour* close to the background makes shapes hard to see.
- **Settings › Reset All Settings** goes back to the start.

### 24.7 A file does not open, or shows nothing

See section 8.5. In short: read the message, look in the F3D log at the *debug* level, try **Force a reader**, and check that **Help › Supported File Formats** lists the format.

### 24.8 Everything is very slow, or the window stops responding

- **While a file opens**, the window does not respond until F3D has read it (chapter 26). Very large files, such as scans with tens of millions of points, can take a minute or more, and need memory to match.
- **While viewing**, turn off expensive effects: *ssaa* anti-aliasing, *ambient occlusion*, *depth peeling* transparency, environment lighting. Use *fxaa*.
- **Frames per second** (View › On-screen information) shows how fast the view is drawn.
- On a laptop with two graphics chips, make sure 3dOpenView uses the fast one. On Windows, choose it in **Settings › System › Display › Graphics**.

### 24.9 Double-clicking a 3D file does not open 3dOpenView

See chapter 22. On Linux, close and reopen the file manager, or log out and in. On Windows, confirm the choice in **Settings › Apps › Default apps › 3dOpenView**. Register again if you moved the program.

### 24.10 A setting does nothing

- Its footer may say *command only*: it is for the `f3d` program or for Save Image (section 7.2).
- It may need something the model does not have: data colouring needs data arrays, animation settings need an animation, texture settings need texture coordinates.
- It may be one that takes effect when the file loads: 3dOpenView reloads the file for you, but a very large file takes time.
- Ray tracing is not in this build (chapter 11).

### 24.11 The f3d program shows a copied command differently

- The `f3d` program reads its own settings files, and 3dOpenView does not (section 21.4). Add `--no-config` to compare like with like.
- The `f3d` program's window has its own size: add `--resolution=W,H`.
- A different F3D version may have different defaults. 3dOpenView 1.0 uses F3D 4.0.1 (**Help › About F3D**).

### 24.12 Batch Render reports a failure

The reason is shown after the ✗. Usually the file could not be read: check it by opening it in the main window. If "The render process stopped unexpectedly" appears, run the self-test (chapter 25) and report the problem with its details.

## 25. The self-test and reporting a problem

### 25.1 The self-test

`3dopenview --self-test` checks the installation and prints a report (on Windows, `3dopenview.exe --self-test report.txt` writes it to a file, because a windowed program has no console). It opens a window for a few seconds. It checks:

| Check | What it proves |
|---|---|
| versions | 3dOpenView, F3D, VTK, Qt, Python and the operating system |
| settings and help | The settings catalogue and its help are complete |
| file formats | F3D's readers are present |
| render worker | A picture can be made by the background renderer (Save Image and Batch Render) |
| main window | The 3D view starts and draws the sample model, and which OpenGL driver it uses |
| rendered image | A rendered picture has real content |
| settings file | Settings files can be written and read back |
| default-viewer plan | The file-association plan can be made (nothing is written) |

The last line is `RESULT: PASS` or `RESULT: FAIL`, and the program exits with status 0 or 1, so scripts can use it.

### 25.2 Reporting a problem

**Help › Report a Problem…** shows the details that help to find a fault: the versions, the operating system, the Qt platform and the OpenGL driver. They contain no personal information. **Copy Details** copies them. **Open the Issue Page** opens the project's issue tracker on GitHub, where you can describe what you did, what you expected and what happened, and paste the details. A GitHub account is needed to post there.

![Report a Problem: the details to include in a report.](images/report-problem.png){width=60%}

Please include:

- what you did, step by step;
- what you expected and what happened;
- the details from the dialog;
- the self-test report, if the problem is about starting or drawing;
- if a particular file is involved and you can share it, the file, or a small file that shows the same problem.

## 26. Known limitations

- **Opening a large file blocks the window** until F3D has read it, and cannot be cancelled. F3D reads files on the same thread that draws the window, and offers no way to read a file in the background. The busy cursor shows that the program is working.
- **Windows cannot be made the default silently** (chapter 22): you confirm in Settings.
- **Releases are not code-signed**: SmartScreen may warn on Windows.
- **No ray tracing** in the standard build (chapter 11).
- **No video recording** in 3dOpenView itself: the video settings are for the `f3d` program. A turntable batch (chapter 19) plus FFmpeg makes a video.
- **Some live changes reload the file**: settings that F3D applies only when reading a file, and *Show normals* and *Normal arrow size* (F3D does not redraw them live while the grid is on).
- **No macOS or ARM builds yet** (section 2.1).
- 3dOpenView works around several F3D behaviours (for example, settings that do not return to "unset" in F3D 4.0.1). The project's `upstream/FINDINGS.md` lists them.

## 27. Keyboard and mouse

The keys in the 3D view come from F3D itself. **Help › Keyboard & Mouse Shortcuts** (`Ctrl+/`) shows this list in the program, where it can be printed or saved as a web page.

<!-- BEGIN GENERATED: shortcuts -->
#### 3dOpenView's menu shortcuts

| Key | Command |
|---|---|
| `Ctrl+B` | Batch Render |
| `Ctrl+/` | Keyboard & Mouse Shortcuts |
| `Ctrl+L` | Load Settings File |
| `PgDown` | Next ▶ |
| `Ctrl+O` | Open |
| `Ctrl+Q` | Quit |
| `F5` | Reload |
| `Ctrl+R` | Reset view |
| `Ctrl+E` | Save Image |
| `Ctrl+Shift+S` | Save Settings File |
| `F1` | User Guide |
| `PgUp` | ◀ Previous |

#### Mouse in the 3D view (from F3D)

- Click and drag with the left mouse button to rotate around the focal point of the camera.
- Hold Shift then Click and drag with the left mouse button to translate the camera.
- Hold Ctrl then Click and drag with the left mouse button to rotate around the axis of the camera.
- Hold Shift then Click and drag horizontally with the right mouse button to rotate the HDRI.
- Click and drag vertically with the right mouse button to zoom in/out.
- Move the mouse wheel to zoom in/out.
- Hold Ctrl, then Click and drag vertically with the right mouse button to zoom in/out to mouse position.
- Hold Ctrl, then Move the mouse wheel to zoom in/out to mouse position.
- Click and drag with the middle mouse button to translate the camera.
- Click with the middle mouse button to center the camera on the point under the cursor (hold Shift to allow forward or backward movement).

#### Keys in the 3D view (from F3D)

Click the 3D view first so that it has the keyboard. `Any+` means the key works with or without Shift, Ctrl or Alt.


**Scene**

| Key | What it does |
|---|---|
| `W` | Animation |
| `S` | Color mode |
| `Y` | Color array |
| `Shift+Y` | Color component |
| `P` | Blending |
| `Q` | Ambient occlusion |
| `A` | Anti-aliasing |
| `T` | Toggle tone mapping |
| `E` | Toggle edges display |
| `X` | Toggle axes display |
| `G` | Toggle grid display |
| `Shift+X` | Toggle axes grid display |
| `N` | Filename |
| `M` | Metadata |
| `Shift+N` | HDRI filename |
| `H` | Scene hierarchy |
| `V` | Volume rendering |
| `Ctrl+N` | Normal glyphs |
| `O` | Point sprites |
| `K` | Interaction style |
| `F` | HDRI ambient lighting |
| `J` | Skybox mode |
| `L` | Increase lights intensity |
| `Shift+L` | Decrease lights intensity |
| `Ctrl+P` | Increase opacity |
| `Shift+P` | Decrease opacity |
| `Shift+A` | Armature |
| `Ctrl+Y` | Set scene up direction to +Y |
| `Ctrl+Z` | Set scene up direction to +Z |

**Camera**

| Key | What it does |
|---|---|
| `Any+1` | Front View camera |
| `Any+2` | Rotate camera down |
| `Any+3` | Right View camera |
| `Any+4` | Rotate camera right |
| `Any+5` | Orthographic Projection |
| `Any+6` | Rotate camera left |
| `Any+7` | Top View camera |
| `Any+8` | Rotate camera up |
| `Any+9` | Isometric View camera |

**Others**

| Key | What it does |
|---|---|
| `F1` | Cheatsheet *(3dOpenView's menu command wins)* |
| `Escape` | Console |
| `Any+Colon` | Minimal console |
| `Ctrl+Q` | Stop the interactor *(3dOpenView's menu command wins)* |
| `Return` | Reset camera to initial parameters |
| `Space` | Play/Pause animation if any |
| `Ctrl+Shift+Space` | Play/Pause animation backward if any |
| `Drop` | Add files to the scene |
| `Shift+V` | Verbose level |
<!-- END GENERATED: shortcuts -->

## 28. Supported file formats

Every reader in 3dOpenView's copy of F3D, with its extensions. The last column shows the extensions offered in **Settings › Default 3D Viewer…** (chapter 22). Picture formats and very general extensions are not offered there. **Help › Supported File Formats** shows F3D's own list.

<!-- BEGIN GENERATED: formats -->
59 readers in this build (F3D 4.0.1).

| Format | Extensions | Reader | Plugin | Offered as default viewer for |
|---|---|---|---|---|
| 3D Gaussian splats | `.splat` | `Splat` | native | .splat |
| 3D Manufacturing Format | `.3mf` | `3MF` | assimp | .3mf |
| Additive Manufacturing Format | `.amf` | `AMF` | assimp | .amf |
| Airborne Topographic Mapper QFIT | `.qi` | `QFIT` | pdal | — |
| Alembic | `.abc` | `Alembic` | alembic | .abc |
| AutoCAD DXF | `.dxf` | `DXF` | assimp | .dxf |
| Autodesk 3D Studio | `.3ds` | `3DS` | native | .3ds |
| Binary Point File | `.bpf` | `BinaryPointFile` | pdal | .bpf |
| BMP Image | `.bmp` | `BMP` | native | — |
| CityGML | `.gml` | `CityGML` | native | — |
| COLLADA | `.dae` | `COLLADA` | assimp | .dae |
| Compressed 3D gaussian splats | `.spz` | `SPZ` | native | .spz |
| DICOM | `.dcm` | `DICOM` | native | — |
| DirectX File Format | `.x` | `DirectX` | assimp | — |
| Draco | `.drc` | `Draco` | draco | .drc |
| Esri Scene Layer Package | `.slpk` | `SLPK` | pdal | .slpk |
| Exodus II | `.e`, `.ex2`, `.exo`, `.g` | `ExodusII` | hdf | .ex2, .exo |
| Filmbox | `.fbx` | `FBX` | assimp | .fbx |
| FreeCAD Standard | `.fcstd` | `FCStd` | occt | .fcstd |
| GL Transmission Format | `.gltf` | `GLTFDraco` | draco | .gltf |
| GL Transmission Format | `.gltf` | `GLTF` | native | .gltf |
| GL Transmission Format (binary) | `.glb` | `GLBDraco` | draco | .glb |
| GL Transmission Format (binary) | `.glb` | `GLB` | native | .glb |
| HDR Radiance Image | `.hdr`, `.pic` | `HDR` | native | — |
| Industry Foundation Classes | `.ifc` | `IFC` | webifc | .ifc |
| Initial Graphics Exchange Specification | `.iges`, `.igs` | `IGES` | occt | .iges, .igs |
| JPEG Image | `.jpeg`, `.jpg` | `JPEG` | native | — |
| LASer format for lidar point cloud | `.las`, `.laz` | `LAS` | pdal | .las, .laz |
| Leica Cyclone | `.ptx` | `LeicaCyclonePTX` | pdal | .ptx |
| MetaImage | `.mha`, `.mhd` | `MetaImage` | native | .mha, .mhd |
| Nearly Raw Raster Data | `.nhdr`, `.nrrd` | `Nrrd` | native | .nhdr, .nrrd |
| NetCDF | `.cdf`, `.nc`, `.ncdf` | `NetCDF` | hdf | — |
| Object File Format | `.off` | `OFF` | assimp | .off |
| Open CASCADE BRep | `.brep` | `BREP` | occt | .brep |
| Open CASCADE XBF | `.xbf` | `XBF` | occt | .xbf |
| OpenEXR Image | `.exr` | `EXR` | native | — |
| Optech Corrected Sensor Data | `.csd` | `OptechCSD` | pdal | — |
| PNG Image | `.png` | `PNG` | native | — |
| Point Cloud | `.pts` | `PTS` | native | — |
| Point Cloud Data | `.pcd` | `PCD` | pdal | .pcd |
| Polygon | `.ply` | `PLYReader` | native | .ply |
| Quake 1 MDL model | `.mdl` | `QuakeMDL` | native | .mdl |
| Smoothed Best Estimate of Trajectory | `.sbet` | `SBET` | pdal | — |
| Standard Triangle Language | `.stl` | `STL` | native | .stl |
| STEP ISO 10303 | `.210`, `.p21`, `.step`, `.stp`, `.stpnc` | `STEP` | occt | .step, .stp |
| TerraScan binary files | `.bin` | `TerraScanBIN` | pdal | — |
| TGA Image | `.tga` | `TGA` | native | — |
| TIFF | `.tif`, `.tiff` | `TIFF` | native | — |
| VRML | `.vrml`, `.wrl` | `VRMLReader` | native | .vrml, .wrl |
| VTK Legacy | `.vtk` | `VTKLegacy` | native | .vtk |
| VTK XML ImageData | `.vti` | `VTKXMLVTI` | native | .vti |
| VTK XML MultiBlock | `.vtm` | `VTKXMLVTM` | native | .vtm |
| VTK XML PolyData | `.vtp` | `VTKXMLVTP` | native | .vtp |
| VTK XML RectangularGrid | `.vtr` | `VTKXMLVTR` | native | .vtr |
| VTK XML StructuredGrid | `.vts` | `VTKXMLVTS` | native | .vts |
| VTK XML UnstructuredGrid | `.vtu` | `VTKXMLVTU` | native | .vtu |
| VTKHDF | `.vtkhdf` | `VTKHDF` | hdf | .vtkhdf |
| Wavefront OBJ | `.obj` | `OBJ` | native | .obj |
| WebP Image | `.webp` | `WebP` | native | — |
<!-- END GENERATED: formats -->

## 29. Every setting

All 151 settings, panel by panel and group by group, in the order the program shows them. For each setting:

- its level;
- its command-line spellings;
- its F3D engine option name, where it has one (for settings files, `-D`, and F3D's console);
- its choices or range, and its default;
- how a change takes effect in 3dOpenView: *live* (at once), *command only* (used where stated), *shows information*, or *in pasted commands and settings files*;
- the longer help text, where there is one.

The same information is on each setting's **?** page in the program (section 7.4), together with F3D's own description.

<!-- BEGIN GENERATED: options -->
### View panel (41 settings)

#### View › Camera & navigation

**Up direction** — Which axis points up: Z for CAD and 3D-printing files, Y for glTF and game models.\
*Basic* · `--up` · engine option `scene.up_direction` · default +Z for most files, +Y for glTF/GLB, USD, FBX, VRM, VRML/X3D, COLLADA and OBJ · live

Different programs disagree about which way is up. CAD packages, slicers and most engineering formats treat Z as vertical; glTF, games and many mesh tools treat Y as vertical. If a model appears lying on its side or upside down, change this.

3dOpenView picks Z-up for most files and Y-up for formats that are Y-up by specification (glTF/GLB, USD, FBX and similar). The grid, the axis widget, the lighting and the camera all follow this setting.

**Mouse interaction style** — Default turntable rotation, free trackball rotation, or 2D (pan and zoom only).\
*Standard* · `--interaction-style` · engine option `interactor.style` · choices `default`, `trackball`, `2d` · default `default` · live

**Invert mouse-wheel zoom** — Swap the zoom direction of the mouse wheel and right-drag.\
*Standard* · `--invert-zoom` · engine option `interactor.invert_zoom` · default `false` · live

**Orthographic projection** — No perspective: parallel lines stay parallel, as in an engineering drawing.\
*Standard* · `--camera-orthographic` · engine option `scene.camera.orthographic` · default not set (the model's own value is used) · live

**Camera from the file** — Look through one of the cameras stored in the file, if it has any. Applies when loading.\
*Expert* · `--camera-index` · engine option `scene.camera.index` · default not set (the model's own value is used) · live; takes effect when the file is (re)loaded

#### View › Camera placement

**Camera position** — Place the camera at exact X, Y, Z coordinates.\
*Expert* · `--camera-position` · live

**Camera target point** — The point the camera looks at (X, Y, Z).\
*Expert* · `--camera-focal-point` · live

**Camera up vector** — Which direction is up on screen for the camera.\
*Expert* · `--camera-view-up` · live

**Camera field of view** — Viewing angle in degrees; smaller zooms in like a telephoto lens.\
*Expert* · `--camera-view-angle` · live

**Camera direction** — The direction the camera looks in, towards the target point.\
*Expert* · `--camera-direction` · live

**Camera zoom factor** — Zoom relative to the automatic fit-to-model view (1 = fit).\
*Expert* · `--camera-zoom-factor` · live

**Camera azimuth** — Turn the camera around the model sideways, in degrees, after the other camera settings.\
*Expert* · `--camera-azimuth-angle` · default `0.0` · live

**Camera elevation** — Raise or lower the camera around the model, in degrees, after the other camera settings.\
*Expert* · `--camera-elevation-angle` · default `0.0` · live

#### View › On-screen information

**Axis widget** — Show the small X/Y/Z compass in the corner of the view.\
*Basic* · `--axis` · engine option `ui.axis` · default `false` · live

A small compass in the bottom-right corner showing which way the X (red), Y (green) and Z (blue) axes point. It turns with the model, so it always tells you which way you are looking from.

**X axis colour** — Colour of the X axis in the axis widget and on the grid.\
*Expert* · `--x-color` · engine option `ui.x_color` · default `#f94306` · live

**Y axis colour** — Colour of the Y axis in the axis widget and on the grid.\
*Expert* · `--y-color` · engine option `ui.y_color` · default `#7aff7a` · live

**Z axis colour** — Colour of the Z axis in the axis widget and on the grid.\
*Expert* · `--z-color` · engine option `ui.z_color` · default `#788bff` · live

**Show file name** — Display the name of the open file at the top of the view.\
*Basic* · `--filename` `-n` · engine option `ui.filename` · default `false` · live

Writes the open file's name across the top of the view. Useful when comparing several files, or when taking screenshots that need to say what they show.

**File name text** — The text shown by 'Show file name' (normally filled in automatically).\
*Expert* · engine option `ui.filename_info` · live

**Show model information** — Overlay details of the model: points, cells, data arrays and bounds.\
*Standard* · `--metadata` · engine option `ui.metadata` · default `false` · live

**Show parts tree** — A tree of the model's parts with tick boxes to hide or show each part.\
*Standard* · `--scene-hierarchy` · engine option `ui.scene_hierarchy.enable` · default `false` · live

**Parts tree width** — Maximum width of the parts tree, in pixels.\
*Expert* · engine option `ui.scene_hierarchy.max_width` · default `600` · live

**Frames per second** — Show how many frames per second the view is drawing (a speed check).\
*Standard* · `--fps` · engine option `ui.fps` · default `false` · live

**Notifications** — Show short messages at the bottom left when a setting changes.\
*Standard* · `--notifications` · engine option `ui.notifications.enable` · default `false` · live

**Show keys in notifications** — Include the key that was pressed in each notification.\
*Expert* · engine option `ui.notifications.show_bindings` · default `false` · live

**Keyboard cheat sheet** — Overlay F3D's list of keyboard shortcuts on the view.\
*Standard* · engine option `ui.cheatsheet` · default `false` · live

**F3D console** — Open F3D's built-in command console over the view.\
*Expert* · engine option `ui.console` · default `false` · live

**Quick command line** — A one-line F3D command prompt for a single command.\
*Expert* · engine option `ui.minimal_console` · default `false` · live

**Loading progress bar** — Show a progress bar while a file loads. Applies when loading.\
*Standard* · `--loading-progress` · engine option `ui.loader_progress` · default `false` · live; takes effect when the file is (re)loaded

**Loading bar colour** — Colour of the loading progress bar.\
*Expert* · engine option `ui.loader_progress_color` · default `#f9b208` · live

**Drop zone** — Show F3D's 'drop a file here' area when nothing is loaded.\
*Expert* · engine option `ui.drop_zone.enable` · default `false` · live

**Drop zone logo** — Show the F3D logo in the drop zone.\
*Expert* · engine option `ui.drop_zone.show_logo` · default `false` · live

**Drop zone key hints** — Extra key bindings to list in the drop zone, separated by spaces.\
*Expert* · engine option `ui.drop_zone.custom_binds` · live

#### View › On-screen text

**Font file** — Font for on-screen text; pick one with the characters you need (e.g. Hindi file names).\
*Expert* · `--font-file` · engine option `ui.font_file` · default not set (the model's own value is used) · live

**Text colour** — Colour of on-screen text.\
*Standard* · `--font-color` · engine option `ui.font_color` · default `#f4f4f4` · live

**Text size** — Scale on-screen text up or down (useful on high-resolution screens).\
*Standard* · `--font-scale` · engine option `ui.scale` · range 0 to 10 · default `1` · live

**Text backdrop colour** — Colour of the panel behind on-screen text.\
*Expert* · `--backdrop-color` · engine option `ui.backdrop.color` · default `#141414` · live

**Text backdrop opacity** — How solid the panel behind on-screen text is (0 clear, 1 solid).\
*Expert* · `--backdrop-opacity` · engine option `ui.backdrop.opacity` · range 0 to 1 · default `0.9` · live

#### View › Window

**Image / window size** — Width and height in pixels, used for saved images and the standalone F3D window.\
*Standard* · `--resolution` · default `1000, 600` · command only (used by Save Image)

**Window position** — Screen position of the standalone F3D window (top-left corner, in pixels).\
*Expert* · `--position` · command only (used by the f3d window)

**Follow Windows display scaling** — Scale text and window size by the Windows display-scaling factor (Windows only).\
*Expert* · `--dpi-aware` · engine option `ui.dpi_aware` · default `false` · live

### Look panel (34 settings)

#### Look › Grid

**Grid** — Show a floor grid under the model.\
*Basic* · `--grid` · engine option `render.grid.enable` · default `false` · live

A grid on the floor plane under the model, at right angles to the Up direction. It helps judge size and orientation. The grid spacing is chosen automatically to suit the model unless you set a grid unit.

**Grid square size** — Size of one grid square in model units (automatic if not set).\
*Standard* · `--grid-unit` · engine option `render.grid.unit` · default not set (the model's own value is used) · live

**Grid subdivisions** — How many finer lines divide each grid square.\
*Standard* · `--grid-subdivisions` · engine option `render.grid.subdivisions` · default `10` · live

**Grid colour** — Colour of the grid lines.\
*Standard* · `--grid-color` · engine option `render.grid.color` · default `#000000` · live

**Grid opacity** — How solid the grid lines are; 0 shows only the reflection.\
*Standard* · `--grid-opacity` · engine option `render.grid.opacity` · default `1` · live

**Grid reflection** — Make the floor reflect the model, like a polished surface.\
*Standard* · `--grid-reflection` · engine option `render.grid.reflection` · default `0` · live

**Grid at origin** — Put the grid at the model's true origin (0,0,0) instead of under the model.\
*Standard* · `--grid-absolute` · engine option `render.grid.absolute` · default `false` · live

**Measuring axes** — Show labelled axes with tick marks around the model's bounding box.\
*Standard* · `--axes-grid` · engine option `render.axes_grid.enable` · default `false` · live

#### Look › Display

**Show edges** — Draw the outline of every face (the mesh triangles or polygons).\
*Basic* · `--edges` · engine option `render.show_edges` · default not set (the model's own value is used) · live

Draws a thin line along every edge of the model's faces, so you can see how the surface is built from triangles or polygons. Good for checking mesh quality and density before 3D printing. Keyboard: E.

**Edge line width** — Thickness of edge lines, in pixels.\
*Standard* · `--line-width` · engine option `render.line_width` · range 0 to 10 · default not set (the model's own value is used) · live

**Point size** — Size of points when the model is drawn as points, in pixels.\
*Standard* · `--point-size` · engine option `render.point_size` · range 0 to 10 · default not set (the model's own value is used) · live

**Back faces** — Show or hide the inside surfaces of faces. Applies when loading.\
*Expert* · `--backface-type` · engine option `render.backface_type` · choices `visible`, `hidden` · default not set (the model's own value is used) · live; takes effect when the file is (re)loaded

**Show skeleton** — Show the bones of an animated character (glTF files only).\
*Standard* · `--armature` · engine option `render.armature.enable` · default `false` · live

**Background colour** — Colour behind the model.\
*Basic* · `--background-color` · engine option `render.background.color` · default `#333333` · live

The colour behind the model. Dark grey is the default; white is often better for screenshots that go into documents. Ignored when an HDRI sky is shown (Lighting panel).

#### Look › Surface

**Model colour** — Paint the whole model one colour, replacing the file's own colours.\
*Basic* · `--color` · engine option `model.color.rgb` · default not set (the model's own value is used) · live

Gives the model a single colour, replacing the colours stored in the file. STL files carry no colour at all, so this is the way to give them one. Only applies when colouring is set to 'Material' (Data colouring panel), which is the normal setting.

**Model opacity** — Make the model see-through (0 invisible, 1 solid). Works best with blending on.\
*Standard* · `--opacity` · engine option `model.color.opacity` · range 0 to 1 · default not set (the model's own value is used) · live

**Flat colour (no shading)** — Switch off lighting on the model so every face shows its plain colour.\
*Standard* · `--unlit` · engine option `model.unlit` · default not set (the model's own value is used) · live

**Checkerboard texture** — Replace the model's texture with a checkerboard (to check texture mapping). Applies when loading.\
*Expert* · `--checkerboard` · engine option `model.checkerboard.enable` · default `false` · live; takes effect when the file is (re)loaded

#### Look › Material

**Metallic** — How metal-like the surface is (0 plastic, 1 metal).\
*Standard* · `--metallic` · engine option `model.material.metallic` · range 0 to 1 · default not set (the model's own value is used) · live

**Roughness** — How rough the surface is (0 mirror-smooth, 1 matt).\
*Standard* · `--roughness` · engine option `model.material.roughness` · range 0 to 1 · default not set (the model's own value is used) · live

**Refractive index** — Index of refraction of the surface (1.0 to 2.5); affects reflections.\
*Expert* · `--base-ior` · engine option `model.material.base_ior` · range 1 to 2.5 · default not set (the model's own value is used) · live

**Glow colour** — Colour that multiplies the model's glow texture, if it has one.\
*Expert* · `--emissive-factor` · engine option `model.emissive.factor` · default not set (the model's own value is used) · live

#### Look › Textures

**Matcap image** — Shade the model from a 'material capture' image; overrides all other surface settings.\
*Expert* · `--texture-matcap` · engine option `model.matcap.texture` · default not set (the model's own value is used) · live

**Colour texture** — Image file that colours the model's surface.\
*Expert* · `--texture-base-color` · engine option `model.color.texture` · default not set (the model's own value is used) · live

**Material texture** — Image holding occlusion, roughness and metallic values (ORM map).\
*Expert* · `--texture-material` · engine option `model.material.texture` · default not set (the model's own value is used) · live

**Glow texture** — Image that sets which parts of the model glow.\
*Expert* · `--texture-emissive` · engine option `model.emissive.texture` · default not set (the model's own value is used) · live

**Normal map** — Image that adds fine surface detail by bending the lighting.\
*Expert* · `--texture-normal` · engine option `model.normal.texture` · default not set (the model's own value is used) · live

**Normal map strength** — How strongly the normal map bends the lighting.\
*Expert* · `--normal-scale` · engine option `model.normal.scale` · range 0 to 3 · default not set (the model's own value is used) · live

**Texture transform** — Move, scale or rotate all textures on the model (2D transform).\
*Expert* · `--textures-transform` · engine option `model.textures_transform` · default not set (the model's own value is used) · live

#### Look › Points & normals

**Point style** — Draw points as spheres, discs, Gaussian splats and so on instead of dots.\
*Standard* · `--point-sprites` · engine option `model.point_sprites.type` · choices `none`, `sphere`, `gaussian`, `circle`, `stddev`, `bound`, `cross` · default `none` · live

**Point style size** — Size of the styled points.\
*Standard* · `--point-sprites-size` · engine option `model.point_sprites.size` · range 1 to 100 · default `10` · live

**Fixed point size** — Keep styled points the same size whatever the size of the model.\
*Expert* · `--point-sprites-absolute-size` · engine option `model.point_sprites.absolute_size` · default `false` · live

**Show normals** — Draw arrows showing which way each vertex faces (checks inverted faces).\
*Standard* · `--normal-glyphs` · engine option `model.normal_glyphs.enable` · default `false` · live

**Normal arrow size** — Length of the normal arrows.\
*Standard* · `--normal-glyphs-scale` · engine option `model.normal_glyphs.scale` · range 0 to 10 · default `1` · live

### Lighting & Effects panel (15 settings)

#### Lighting & Effects › Lighting

**Light brightness** — Make every light in the scene brighter or dimmer (1 = normal).\
*Basic* · `--light-intensity` · engine option `render.light.intensity` · range 0 to 5 · default `1` · live

Brightens or dims all the lighting at once, including light from an HDRI environment. Raise it if the model looks too dark, lower it if colours look washed out.

**Environment image (HDRI)** — A panoramic image used to light the model realistically (.hdr, .exr, .png, .jpg …).\
*Standard* · `--hdri-file` · engine option `render.hdri.file` · default not set (the model's own value is used) · live

**Light from environment** — Light the model with the environment image, with realistic reflections.\
*Standard* · `--hdri-ambient` · engine option `render.hdri.ambient` · default `false` · live

**Show environment as sky** — Show the environment image behind the model: off, sharp, or blurred.\
*Standard* · `--hdri-skybox` · engine option `render.background.skybox` · choices `disabled`, `enabled`, `blurred` · default `disabled` · live

**Sky blur amount** — How strongly the sky is blurred when 'blurred' is chosen.\
*Expert* · `--blur-coc` · engine option `render.background.blur_coc` · range 0 to 100 · default `20` · live

**Show environment file name** — Display the environment image's file name at the top of the view.\
*Expert* · `--hdri-filename` · engine option `ui.hdri_filename` · default `false` · live

#### Lighting & Effects › Effects

**Smooth edges (anti-aliasing)** — Remove jagged, stair-step edges: FXAA fast, TAA balanced, SSAA best quality.\
*Basic* · `--anti-aliasing` · engine option `render.effect.antialiasing.mode` · choices `none`, `fxaa`, `ssaa`, `taa` · default `none` · live

Smooths the jagged 'stair-step' look of slanted edges.

- None — fastest, jagged edges.
- FXAA — fast and good enough for most models.
- TAA — balanced; very smooth when the view is still.
- SSAA — best quality, slowest; good for final screenshots.

**Contact shadows (ambient occlusion)** — Darken corners and crevices so shapes read more clearly in depth.\
*Standard* · `--ambient-occlusion` · engine option `render.effect.ambient_occlusion` · default `false` · live

**Tone mapping** — Map very bright colours to what the monitor can show (helps with HDRI lighting).\
*Standard* · `--tone-mapping` · engine option `render.effect.tone_mapping` · default `false` · live

**Transparency method** — How see-through surfaces are drawn: depth peeling for quality, sorting for Gaussian splats.\
*Expert* · `--blending` · engine option `render.effect.blending.mode` · choices `none`, `ddp`, `sort`, `sort_cpu`, `stochastic` · default `none` · live

**Show depth image** — Show distance from the camera as greyscale instead of the normal picture.\
*Expert* · `--display-depth` · engine option `render.effect.display_depth` · default `false` · live

**Final shader** — A GLSL shader applied to the finished image (for custom effects).\
*Expert* · `--final-shader` · engine option `render.effect.final_shader` · default not set (the model's own value is used) · live

#### Lighting & Effects › Ray tracing

**Ray tracing** — Photo-realistic rendering (needs an F3D build with ray tracing).\
*Expert* · `--raytracing` · engine option `render.raytracing.enable` · default `false` · live

**Ray tracing samples** — Samples per pixel: more is smoother but slower.\
*Expert* · `--raytracing-samples` · engine option `render.raytracing.samples` · range 1 to 50 · default `5` · live

**Ray tracing denoise** — Remove the speckled noise from ray-traced images.\
*Expert* · `--raytracing-denoise` · engine option `render.raytracing.denoise` · default `false` · live

### Data colouring panel (13 settings)

#### Data colouring › Colouring

**Colour by** — Material (the file's own colours), Data (colour by values with a colour map), or Direct (values are colours).\
*Standard* · `--coloring-mode` · engine option `model.coloring` · choices `material`, `scivis`, `direct` · default `material` · live

**Data array** — Which data array in the file to colour by (e.g. temperature, stress).\
*Standard* · `--coloring-array` · engine option `model.scivis.array_name` · default not set (the model's own value is used) · live

**Data on points or cells** — Use data stored on the points, on the cells, or whichever is found.\
*Expert* · `--coloring-field` · engine option `model.scivis.field` · choices `any`, `points`, `cells` · default `any` · live

**Data component** — For vector data, colour by one component (X, Y …) instead of the magnitude.\
*Expert* · `--coloring-component` · engine option `model.scivis.component` · default not set (the model's own value is used) · live

**Colour range** — The data values mapped to the two ends of the colour map (automatic if not set).\
*Standard* · `--coloring-range` · engine option `model.scivis.range` · default not set (the model's own value is used) · live

**Colour key** — Show the colour bar that explains which colour means which value.\
*Standard* · `--coloring-scalar-bar` · engine option `ui.scalar_bar` · default `false` · live

#### Data colouring › Colour map

**Colour map** — The sequence of colours used for data values.\
*Standard* · `--colormap` · engine option `model.scivis.colormap` · default `0,0,0,0,0.4,0.9,0,0,0.8,0.9,0.9,0,1,1,1,1` · live

**Colour map file** — Load a colour map from an image file or a named preset.\
*Expert* · `--colormap-file` · command only (used by f3d command)

**Colour steps** — Use this many separate colour bands instead of a smooth gradient.\
*Expert* · `--colormap-discretization` · engine option `model.scivis.discretization` · range 1 to 1024 · default not set (the model's own value is used) · live

#### Data colouring › Volumes

**Volume rendering** — Show 3D image data (CT or MRI scans) as a translucent volume.\
*Standard* · `--volume` · engine option `model.volume.enable` · default `false` · live

**Invert volume opacity** — Make low values solid and high values clear instead of the other way round.\
*Expert* · `--volume-inverse` · engine option `model.volume.inverse` · default `false` · live

**Volume opacity map** — Pairs of value and opacity that set how see-through each value is.\
*Expert* · `--volume-opacity-map` · engine option `model.scivis.opacity_map` · default `0,0,1,1` · live

**Volume opacity file** — Load the volume opacity map from a file.\
*Expert* · `--volume-opacity-file` · command only (used by f3d command)

### Animation panel (7 settings)

#### Animation › Animation

**Play animation on open** — Start playing the file's animation as soon as it loads. Applies when loading.\
*Standard* · `--animation-autoplay` · engine option `scene.animation.autoplay` · default `false` · live; takes effect when the file is (re)loaded

**Animations to play** — Which of the file's animations to load (numbers; a negative number means all). Applies when loading.\
*Standard* · `--animation-indices` · engine option `scene.animation.indices` · default `0` · live; takes effect when the file is (re)loaded

**Animation speed** — Slow down, speed up or reverse the animation (1 = normal speed).\
*Standard* · `--animation-speed-factor` · engine option `scene.animation.speed_factor` · range 0 to 2 · default `1` · live

**Start at time** — Open the animation at this time, in seconds.\
*Standard* · `--animation-time` · live

**Animation progress bar** — Show a progress bar (simple or detailed) that can be clicked to jump in time.\
*Standard* · `--animation-progress` · engine option `ui.animation_progress` · choices `none`, `default`, `advanced` · default `none` · live

**Progress bar colour** — Colour of the animation progress bar.\
*Expert* · engine option `ui.animation_progress_color` · default `#788bff` · live

**Refresh rate** — How often animation and file watching update, per second (not the drawing speed).\
*Expert* · `--frame-rate` · default `30.0` · live

### Files & Readers panel (27 settings)

#### Files & Readers › Opening files

**File to open** — The model file, files or folder to open.\
*Basic* · `--input` · shows information

The model to show. Use File ▸ Open, drag a file onto the window, or pick from recent files. F3D reads about 60 formats, including STL, STEP, OBJ, PLY, 3MF, glTF/GLB, FBX and VTK files. A folder opens every model in it.

**Several files: show** — One at a time, all together, or grouped by folder.\
*Standard* · `--multi-file-mode` · default `single` · live

**Group files by pattern** — A regular expression that groups related files (e.g. part1, part2) into one view.\
*Expert* · `--multi-file-regex` · live

**Include sub-folders** — When opening a folder, also open files in its sub-folders.\
*Standard* · `--recursive-dir-add` · default `false` · live

**Skip empty files** — If a file shows nothing, skip it and go on to the next one.\
*Expert* · `--remove-empty-file-groups` · default `false` · live

**Largest file to open** — Refuse files bigger than this many MiB (blank for no limit).\
*Expert* · `--max-size` · default `-1` · live

**Reload when the file changes** — Reopen the file automatically whenever it is saved by another program.\
*Standard* · `--watch` · default `false` · live

#### Files & Readers › Readers & plugins

**Force a reader** — Read the file with a chosen reader, ignoring its extension and contents. Applies when loading.\
*Expert* · `--force-reader` · engine option `scene.force_reader` · default not set (the model's own value is used) · live; takes effect when the file is (re)loaded

**Trust the file extension** — Pick the reader from the extension alone, without checking the file's contents.\
*Expert* · `--skip-content-check` · engine option `scene.skip_content_check` · default `false` · live

**List readers** — Show every file format reader available.\
*Standard* · `--list-readers` · shows information

**Plugins to load** — Extra format plugins, comma-separated (e.g. occt for STEP/IGES, assimp, usd).\
*Expert* · `--load-plugins` · live

**Plugin folder** — An extra folder to look in for plugins.\
*Expert* · `--plugins-path` · live

**Find plugins** — Search the standard folders for plugins and list them.\
*Expert* · `--scan-plugins` · shows information

#### Files & Readers › Settings files

**Settings file** — Which F3D settings (configuration) file to use.\
*Standard* · `--config` · default `config` · command only (used by Settings files)

**Ignore settings files** — Start from F3D's defaults, ignoring every settings file.\
*Standard* · `--no-config` · default `false` · command only (used by Settings files)

**Load a saved state** — Restore a saved F3D state: settings, camera, window and files.\
*Expert* · `--load-statefile` · command only (used by Settings files)

**Save state after loading** — Save the complete F3D state to a file once the model has loaded.\
*Expert* · `--save-statefile` · command only (used by Settings files)

**Default state file name** — File name used by F3D's save/load state commands when none is given.\
*Expert* · `--statefile-filename` · command only (used by Settings files)

**Don't remember window or HDRI data** — Turn off F3D's cache (window size and position, environment lighting data).\
*Expert* · `--no-cache` · default `false` · command only (used by f3d command)

#### Files & Readers › Saving images & video

**Save image** — Save the view to a PNG image file.\
*Basic* · `--output` · command only (used by Save Image)

Saves what the view shows as a PNG picture. The picture uses the image size from the View panel, not the size of the window on your screen, so you can make large, sharp images for documents and posters. File names can include the model name and a number automatically.

**Transparent background** — Save images with a see-through background instead of the background colour.\
*Standard* · `--no-background` · default `false` · command only (used by Save Image)

**Screenshot file name** — Name pattern for screenshots taken with F12, e.g. {model}_{n}.png.\
*Standard* · `--screenshot-filename` · default `{app}/{model}_{n}.png` · command only (used by the f3d window (F12))

**Save video** — Record the animation to a raw video file (convert to MP4 with FFmpeg).\
*Expert* · `--output-video` · command only (used by f3d command)

**Video encoder** — Which video encoder to use for 'Save video'.\
*Expert* · `--video-encoder` · command only (used by f3d command)

**Video quality (bitrate)** — Video bitrate in Mbit/s: higher looks better but makes larger files.\
*Expert* · `--video-bitrate` · default `5.0` · command only (used by f3d command)

**Low-latency video** — Send video frames as soon as possible (for live streaming; lowers quality).\
*Expert* · `--video-low-latency` · default `false` · command only (used by f3d command)

**List video encoders** — Show the video encoders available on this computer.\
*Expert* · `--list-video-encoders` · shows information

### Advanced panel (14 settings)

#### Advanced › Information

**F3D command-line help** — Show F3D's own list of command-line options.\
*Expert* · `--help` `-h` · shows information

**F3D version** — Show which F3D version and features are in use.\
*Standard* · `--version` · shows information

**List keyboard shortcuts** — Show every key and mouse binding F3D understands.\
*Standard* · `--list-bindings` · shows information

**List graphics back ends** — Show the graphics systems F3D can draw with on this computer.\
*Expert* · `--list-rendering-backends` · shows information

**Log detail** — How much F3D writes to the log: debug, info, warning, error or quiet.\
*Standard* · `--verbose` · default `info` · live

**Load only, don't draw** — Load the file and report on it without drawing anything (use with log detail).\
*Expert* · `--no-render` · default `false` · command only (used by f3d command)

#### Advanced › Engine

**Graphics back end** — Force a graphics system (auto, EGL, OSMesa, GLX, WGL); EGL or OSMesa draw without a screen.\
*Expert* · `--rendering-backend` · default `auto` · command only (used by f3d command)

**Set any option by name** — Set a raw F3D engine or reader option as name=value (the -D flag).\
*Expert* · `--define` `-D` · in pasted commands and settings files

**Reset an option by name** — Put a raw F3D engine option back to its default (the -R flag).\
*Expert* · `--reset` `-R` · in pasted commands and settings files

**Command script** — Run a file of F3D commands one after another after loading.\
*Expert* · `--command-script` · command only (used by f3d command)

#### Advanced › Testing

**Compare with reference image** — Render and compare against a reference PNG (for automated testing).\
*Expert* · `--reference` · command only (used by f3d command)

**Comparison tolerance** — How different the images may be before the test fails (0.04 = nearly identical).\
*Expert* · `--reference-threshold` · default `0.04` · command only (used by f3d command)

**Record interaction** — Record mouse and keyboard actions to a file for a repeatable test.\
*Expert* · `--interaction-test-record` · command only (used by f3d command)

**Replay interaction** — Replay recorded mouse and keyboard actions from a file after loading.\
*Expert* · `--interaction-test-play` · command only (used by f3d command)
<!-- END GENERATED: options -->

## 30. Command-line switches

`3dopenview [switches] [FILE … | FOLDER …]`. Files and folders given on the command line are opened as with **File › Open** (several files: section 8.4). On Windows, use `3dopenview.exe`.

<!-- BEGIN GENERATED: cli -->
| Switch | What it does |
|---|---|
| `-h, --help` | Show this help message and exit. |
| `FILE … / FOLDER …` | Model files or folders to open. |
| `--level {basic,standard,expert}` | Settings level to start at. |
| `--version` | Print versions and exit. |
| `--self-test [REPORT]` | Check this installation works; report also written to REPORT. |
| `--register-viewer` | Offer 3dOpenView for 3D files in the file manager (this user). |
| `--set-default` | With --register-viewer: make it the default viewer (Windows: opens Settings to confirm). |
| `--unregister-viewer` | Remove what --register-viewer added. |
<!-- END GENERATED: cli -->

Examples:

    3dopenview part.step                       open one file
    3dopenview --level expert ~/scans          open a folder at the Expert level
    3dopenview --self-test report.txt          check the installation
    3dopenview --register-viewer --set-default make it the default 3D viewer

## 31. Built-in presets

The three presets that come with 3dOpenView, as the F3D options they set (chapter 20). Each is a settings file in the program's `data/presets` folder.

<!-- BEGIN GENERATED: presets -->
**3D-print check**: `anti-aliasing=fxaa`, `axis=true`, `grid=true`, `axes-grid=true`, `color=#e0a030`, `metallic=0.0`, `roughness=0.6`, `backface-type=hidden`

**CAD review**: `anti-aliasing=fxaa`, `axis=true`, `grid=true`, `edges=true`, `camera-orthographic=true`, `ambient-occlusion=true`, `tone-mapping=true`

**Presentation**: `anti-aliasing=ssaa`, `tone-mapping=true`, `ambient-occlusion=true`, `background-color=#f2f2f2`, `light-intensity=1.2`
<!-- END GENERATED: presets -->

## 32. Files, settings, privacy and uninstalling

### 32.1 3dOpenView's own preferences

3dOpenView remembers: the level, the recent files, the window's size and arrangement, and the last folders used for opening, images, batches and settings files.

| System | Where |
|---|---|
| Linux | `~/.config/T&C Technology/3dOpenView.conf` (a text file) |
| Windows | The registry, under `HKEY_CURRENT_USER\Software\T&C Technology\3dOpenView` |

To start afresh, quit 3dOpenView and delete that file (Linux) or key (Windows).

### 32.2 Presets

| System | Where |
|---|---|
| Linux | `~/.config/T&C Technology/3dOpenView/presets/` |
| Windows | `%LOCALAPPDATA%\T&C Technology\3dOpenView\presets\` |

**Settings › Presets › Open Presets Folder** opens it. Each preset is a `.json` settings file and can be copied to another computer.

### 32.3 File associations

On Linux, chapter 22 writes:

- `~/.local/share/applications/3dopenview.desktop`;
- `~/.local/share/mime/packages/3dopenview.xml` (definitions of the file types the system did not know);
- the icons in `~/.local/share/icons/hicolor/`;
- with *Make Default*, lines in `~/.config/mimeapps.list`.

On Windows, it writes keys under `HKEY_CURRENT_USER\Software\Classes` (the program identifier `3dOpenView.Model`, and *Open with* entries for each extension), a `Capabilities` key under the 3dOpenView key, and an entry in `RegisteredApplications`. *Remove* deletes all of these.

### 32.4 Privacy

3dOpenView collects nothing and sends nothing. It does not go online except when you ask it to open a web page: the online copy of this guide (only if the guide is not on your computer) and the issue page. The details in **Report a Problem** are shown to you and copied only when you click **Copy Details**. Recent files are stored only in your preferences (section 32.1).

### 32.5 Uninstalling

**Linux, installed with install.sh**: run `./uninstall.sh` from the unpacked download (or download it again). It removes the file associations, the menu entry, the start script and the program. Your preferences and presets stay, in case you install it again. Delete `~/.config/T&C Technology` to remove them too.

**Windows**: first open **Settings › Default 3D Viewer…** and click **Remove**, if you registered it. Then delete the `3dOpenView` folder, and any shortcuts you made. To remove the preferences, delete the registry key in section 32.1 and the presets folder in section 32.2.

## 33. Glossary

**Anti-aliasing** — smoothing the stair-step edges of slanted lines (FXAA, TAA, SSAA).

**Ambient occlusion** — darkening where surfaces meet, imitating how less light reaches corners.

**Array** — a set of numbers stored on a model's points or cells, such as temperature. Arrays can have one component (a number) or several (a vector, such as velocity).

**Bounds** — the smallest box, lined up with the axes, that holds the whole model.

**Cell** — a face (triangle or polygon), line or point of a model.

**Colour map** — the sequence of colours used to show the values of an array.

**Command line** — a text command typed in a terminal, such as `f3d --grid part.stl`.

**Dock** — a panel of the main window that can be moved, detached and closed.

**Engine option** — one of F3D's internal settings, written with dots, such as `render.grid.enable`.

**F3D** — the open-source 3D viewer that 3dOpenView uses to read and draw models (f3d.app).

**glTF / GLB** — a modern format for 3D scenes with materials and animation; GLB is its single-file form.

**HDRI** — a panoramic picture of a place, with real light levels, used to light a model.

**Isometric** — a view from an equal angle between front, side and top.

**Matcap** — a "material capture" picture of a lit sphere, used to shade a whole model.

**Mesh** — a surface made of joined flat faces.

**Normal** — the direction a surface faces. Faces whose normals point inwards look wrong.

**OpenGL** — the graphics interface F3D uses to draw on the screen.

**Orthographic** — a view without perspective: parallel lines stay parallel.

**PBR (physically-based rendering)** — describing materials by *metallic* and *roughness*, so that they look right under any lighting.

**Point cloud** — a model made only of measured points, without a surface.

**Preset** — a named look stored as a settings file (chapter 20).

**Reader** — the part of F3D that understands one file format.

**Settings file (configuration file)** — a JSON file of F3D options, in blocks that can apply to matching files (chapter 21).

**STL** — the most common 3D-printing format: triangles only, no colour, no units.

**STEP / IGES** — CAD exchange formats that describe exact curved surfaces.

**Tone mapping** — fitting a wide range of brightness into what a screen can show.

**Turntable** — a series of pictures taken all around a model (chapter 19).

**Up direction** — which axis of the model points up on screen (section 6.4).

**Volume** — 3D image data, such as a CT scan, that fills space instead of describing a surface.

**VTK** — the Visualization Toolkit, the library F3D is built on.

## 34. Licence and credits

**3dOpenView** © 2026 Rajiv Tyagi, T&C Technology. Free software: you can redistribute it and change it under the terms of the GNU General Public License as published by the Free Software Foundation, version 3 or (at your option) any later version. It is distributed in the hope that it will be useful, but without any warranty; without even the implied warranty of merchantability or fitness for a particular purpose. See the `LICENSE` file for details. Source code: <https://github.com/rajivtctech/3dOpenView>.

3dOpenView is built on:

| Component | By | Licence |
|---|---|---|
| F3D 4.0.1 | the F3D team, f3d.app | BSD-3-Clause |
| VTK | Kitware and contributors | BSD-3-Clause |
| Qt 6 with PySide6 | The Qt Company | LGPL-3.0 |
| Python | Python Software Foundation | PSF License |
| F3D's plugins: Open CASCADE (STEP, IGES, BREP), Assimp (FBX, DAE, 3DS and others), Draco, Alembic, PDAL, web-ifc, HDF5/NetCDF | their authors | their own open-source licences |

**Help › About 3dOpenView** shows the versions in use. The descriptions of F3D's options, mouse controls and keys shown in the program and in chapters 27–29 come from the F3D documentation (BSD-3-Clause).

3dOpenView is a separate project, not affiliated with or endorsed by F3D, Kitware or The Qt Company.
