package okf

import (
	"bytes"
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
)

func TestRunGolden(t *testing.T) {
	for _, name := range []string{"index-mixed", "index-ignores"} {
		t.Run(name, func(t *testing.T) {
			root := filepath.Join(materializeFixture(t, name), "docs")
			args := append([]string{root}, readCaseArgs(t, name)...)
			var stdout, stderr bytes.Buffer
			code := run(args, &stdout, &stderr)
			wantCode, err := strconv.Atoi(strings.TrimSpace(string(readExpected(t, name, "exit.txt"))))
			if err != nil {
				t.Fatal(err)
			}
			if code != wantCode || stdout.String() != string(readExpected(t, name, "stdout.txt")) || stderr.String() != string(readExpected(t, name, "stderr.txt")) {
				t.Fatalf("code=%d stdout=%q stderr=%q", code, stdout.String(), stderr.String())
			}
			assertExpectedTree(t, name, root)
		})
	}
}

func TestRunReminder(t *testing.T) {
	root := t.TempDir()
	writeTestFile(t, filepath.Join(root, "docs", "index.md"), []byte("---\nokf_version: 0.1\n---\n"))
	t.Setenv("CLAUDE_PROJECT_DIR", root)
	var stdout, stderr bytes.Buffer
	code := run([]string{"remind"}, &stdout, &stderr)
	if code != 0 || stderr.Len() != 0 {
		t.Fatalf("code=%d stderr=%q", code, stderr.String())
	}
	exe, err := os.Executable()
	if err != nil {
		t.Fatal(err)
	}
	binary, launcher := pathsFromExecutable(filepath.Clean(exe))
	want := ReminderText + "\n" + fmt.Sprintf("okf binary: %s; run okf commands through the launcher at %s.\n", binary, launcher)
	if stdout.String() != want {
		t.Fatalf("unexpected stdout:\n got: %q\nwant: %q", stdout.String(), want)
	}
}

func TestRunReminderAbsentBundle(t *testing.T) {
	t.Setenv("CLAUDE_PROJECT_DIR", t.TempDir())
	var stdout, stderr bytes.Buffer
	code := run([]string{"remind"}, &stdout, &stderr)
	if code != 0 || stdout.Len() != 0 || stderr.Len() != 0 {
		t.Fatalf("code=%d stdout=%q stderr=%q", code, stdout.String(), stderr.String())
	}
}

func TestRunUsageErrors(t *testing.T) {
	root := t.TempDir()
	cases := [][]string{
		nil,
		{root},
		{root, "unknown"},
		{"remind", "extra"},
		{root, "log", "Update", "alpha.md"},
		{root, "log", "Update", "alpha.md", "Summary"},
	}
	for _, args := range cases {
		var stdout, stderr bytes.Buffer
		code := run(args, &stdout, &stderr)
		if code != 2 || !strings.Contains(stderr.String(), "usage:") {
			t.Fatalf("args=%q code=%d stdout=%q stderr=%q", args, code, stdout.String(), stderr.String())
		}
	}
}

func TestRunIndexRuntimeError(t *testing.T) {
	root := t.TempDir()
	var stdout, stderr bytes.Buffer
	code := run([]string{root, "index"}, &stdout, &stderr)
	if code != 1 || !strings.Contains(stderr.String(), "cannot read") {
		t.Fatalf("code=%d stdout=%q stderr=%q", code, stdout.String(), stderr.String())
	}
}

func TestRunReminderUsesWorkingDirectory(t *testing.T) {
	root := t.TempDir()
	writeTestFile(t, filepath.Join(root, "docs", "index.md"), []byte("---\nokf_version: 0.1\n---\n"))
	t.Setenv("CLAUDE_PROJECT_DIR", "")
	t.Chdir(root)
	var stdout, stderr bytes.Buffer
	code := run([]string{"remind"}, &stdout, &stderr)
	if code != 0 || !strings.Contains(stdout.String(), ReminderText) || stderr.Len() != 0 {
		t.Fatalf("code=%d stdout=%q stderr=%q", code, stdout.String(), stderr.String())
	}
}

func TestRunReminderUnreadableBundle(t *testing.T) {
	root := t.TempDir()
	if err := os.WriteFile(filepath.Join(root, "docs"), []byte("not a directory"), 0600); err != nil {
		t.Fatal(err)
	}
	t.Setenv("CLAUDE_PROJECT_DIR", root)
	var stdout, stderr bytes.Buffer
	code := run([]string{"remind"}, &stdout, &stderr)
	if code != 1 || stderr.Len() == 0 {
		t.Fatalf("code=%d stdout=%q stderr=%q", code, stdout.String(), stderr.String())
	}
}
