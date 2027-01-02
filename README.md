<p align="center"><a href="https://uixmap.com"><img src="site/app/brand/icon.png" width="128" alt="The UIX-Map mark: the letters U, I and X on a folded map"></a></p>

# UIX-Map: UI/UX Design Boards

**Your whole design, drawn before the code.**

UIX-Map is a free plugin for [Claude Code](https://claude.com/claude-code). It studies your product first, asks what it does not know, then designs every page as a board: one HTML file that lives in your project and opens without a network. Each board shows the design in every language, theme, size and state you chose.

**Website: [uixmap.com](https://uixmap.com)** · [The library](https://uixmap.com/#/library) · [Every rule](https://uixmap.com/rules/) · [A whole project](https://uixmap.com/reference/) · [What is new](https://uixmap.com/changes/) · [Read about the plugin](plugins/uixmap/README.md) · [Add a style](CONTRIBUTING.md)

Powered by [Jamkhana LLC](https://jamkhana.com). Independent: not made or endorsed by Anthropic.

## Install

In Claude Code:

```
/plugin install uixmap-ui-ux-design-boards
```

Or open [its page on Claude Marketplace](https://claude.ai/plugins/id/5e2e771e-1b68-45c0-a55d-be42d81f4a96%40anthropic-plugin-directory) and add it there, then restart Claude Code or the Claude app. It needs Python 3.9 or newer, and no account or key.

Then open your project and say what you want:

- "Make the design boards for this project."
- "Build the login board."
- "Change the main colour and show me what it affects."

## Why

Ask a tool for a screen, and you get everybody's screen. Then each page is made alone, and no two agree. UIX-Map works the other way round:

1. **It understands first.** Agents read your project, or ask you when there is no code yet. Each fact names its file and line, and you approve the facts before any design.
2. **It asks once.** The open questions come on one page, each with a proposal and its reason. Your first screen is drawn as a draft meanwhile.
3. **You choose the look.** At least three are drawn on a real screen of your product.
4. **One source.** Colours, type and spacing come from one set of files. Change one, and every board follows.
5. **It takes what you have.** A rough sketch is drawn properly, twice. Boards made elsewhere, a product with only its code, or a Figma file move in as they are, and each new board stands beside its original.
6. **It checks itself.** Scripts measure contrast, missing texts and sizes, one agent reviews each board against its rules, and another judges how it looks. Nothing is approved in your name.

## What is here

| Folder | What it holds |
| --- | --- |
| [plugins/uixmap](plugins/uixmap) | The plugin: 3 skills, 12 agents, 712 design rules and 169 recipes, in English and Arabic |
| [site/library](site/library) | The library: about 500 components and a set of finished screens, each one in every style, in Arabic and English, light and dark |
| [site](site) | The website that shows the library. `python3 site/build.py` makes it |
| [tools/tests](tools/tests) | The tests |

The library is a seed. Take a part, then make it your own. The plugin holds only the names of its parts. When you choose some, Claude opens them on uixmap.com and reads them there, which needs the internet.

For a language model: [uixmap.com/llms.txt](https://uixmap.com/llms.txt).

## More free plugins from us

This is our own promotion: we, [Jamkhana LLC](https://jamkhana.com), make these two as well. Each one works alone, and you do not need them here.

- **[Abo Fles](https://abofles.com)** picks the model and effort for every Claude Code subagent, and ends the task with a receipt in real tokens and dollars. For anyone who runs agents. [On Claude Marketplace](https://claude.com/marketplace/plugins/abo-fles)
- **[DynamicWhere.ex](https://doc.dynamicwhere.com)** is a .NET library that turns a JSON filter into an Entity Framework Core query, and its plugin gives Claude the full reference. For ASP.NET Core and EF Core projects. [On Claude Marketplace](https://claude.com/marketplace/plugins/dynamicwhere-ex)

## Take part

You can add **a new style** to the library. It is one CSS file that dresses the components that exist, and a script checks it before a person does. A **new component** is welcome when it is there for every style, not for one. The conditions stand in [CONTRIBUTING.md](CONTRIBUTING.md). Read them before you draw.

Something is wrong? [Open an issue](https://github.com/Sajadh92/uixmap/issues/new/choose).

## License

[MIT](LICENSE). Icons: Lucide (ISC). Fonts: Google Fonts (OFL 1.1), not stored here: a local build asks Google for them, and uixmap.com serves its own copies.
