package okf

import (
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"time"
)

const usageText = "usage: okf <docs-dir> index | log <Action> <doc-path> <summary> | remind | recommend\n"

func Run(args []string, stdout, stderr io.Writer) int {
	return run(args, stdout, stderr, time.Now())
}

func run(args []string, stdout, stderr io.Writer, now time.Time) int {
	if len(args) == 1 && args[0] == "remind" {
		return runReminder(stdout, stderr)
	}
	if len(args) == 1 && args[0] == "recommend" {
		return runRecommend(os.Stdin, stdout, stderr)
	}
	if len(args) == 2 && args[1] == "index" {
		if err := RegenerateIndex(args[0]); err != nil {
			fmt.Fprintln(stderr, err)
			return 1
		}
		fmt.Fprintln(stdout, "okf: index.md regenerated")
		return 0
	}
	if len(args) == 5 && args[1] == "log" {
		if err := LogAndIndex(args[0], args[2], args[3], args[4], now); err != nil {
			fmt.Fprintln(stderr, err)
			return 1
		}
		fmt.Fprintln(stdout, "okf: index.md regenerated")
		return 0
	}
	fmt.Fprint(stderr, usageText)
	return 2
}

func projectDirectory() (string, error) {
	if dir, ok := os.LookupEnv("CLAUDE_PROJECT_DIR"); ok {
		return dir, nil
	}
	dir, err := os.Getwd()
	if err != nil {
		return "", fmt.Errorf("okf: cannot determine project directory: %w", err)
	}
	return dir, nil
}

// runRecommend is the UserPromptSubmit hook. It prints the hook JSON only when
// there is something to tell Claude.
func runRecommend(stdin io.Reader, stdout, stderr io.Writer) int {
	projectDir, err := projectDirectory()
	if err != nil {
		fmt.Fprintln(stderr, err)
		return 1
	}
	text, err := Recommend(projectDir, filepath.Join(os.TempDir(), recommendStateDir), stdin)
	if err != nil {
		fmt.Fprintln(stderr, err)
		return 1
	}
	if text == "" {
		return 0
	}
	payload, err := json.Marshal(map[string]any{
		"hookSpecificOutput": map[string]string{
			"hookEventName":     "UserPromptSubmit",
			"additionalContext": text,
		},
	})
	if err != nil {
		fmt.Fprintf(stderr, "okf recommend: cannot encode hook output: %v\n", err)
		return 1
	}
	fmt.Fprintln(stdout, string(payload))
	return 0
}

func runReminder(stdout, stderr io.Writer) int {
	projectDir, err := projectDirectory()
	if err != nil {
		fmt.Fprintln(stderr, err)
		return 1
	}
	text, found, err := Reminder(projectDir)
	if err != nil {
		fmt.Fprintln(stderr, err)
		return 1
	}
	if found {
		fmt.Fprintln(stdout, text)
		exe, err := os.Executable()
		if err != nil {
			fmt.Fprintf(stderr, "okf: cannot determine executable path: %v\n", err)
			return 1
		}
		binary, launcher := pathsFromExecutable(filepath.Clean(exe))
		fmt.Fprintf(stdout, "okf binary: %s; run okf commands through the launcher at %s.\n", binary, launcher)
	}
	return 0
}
