package okf

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestReminder(t *testing.T) {
	cases := []struct {
		name   string
		index  string
		want   bool
		err    bool
		absent bool
	}{
		{"LF bundle", "---\nokf_version: 0.1\n---\n", true, false, false},
		{"CRLF bundle", "---\r\nokf_version: 0.1\r\n---\r\n", true, false, false},
		{"empty marker counts as detected", "---\nokf_version:\n---\n", true, false, false},
		{"marker outside frontmatter", "# okf_version: 0.1\n", false, false, false},
		{"unclosed frontmatter", "---\nokf_version: 0.1\n", false, false, false},
		{"no bundle", "", false, false, true},
		{"indented marker is not column zero", "---\n  okf_version: 0.1\n---\n", false, false, false},
		{"nested marker is not column zero", "---\nbundle:\n  okf_version: 0.1\n---\n", false, false, false},
		{"trailing space on closing fence", "---\nokf_version: 0.1\n--- \n", false, false, false},
		{"ellipsis without closing fence", "---\nokf_version: 0.1\n...\n", false, false, false},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			root := t.TempDir()
			if !tc.absent {
				writeTestFile(t, filepath.Join(root, "docs", "index.md"), []byte(tc.index))
			}
			text, found, err := Reminder(root)
			if (err != nil) != tc.err || found != tc.want {
				t.Fatalf("got %q, %v, %v; want found=%v err=%v", text, found, err, tc.want, tc.err)
			}
			if found && text != ReminderText {
				t.Fatalf("unexpected reminder text: %q", text)
			}
			if !found && text != "" {
				t.Fatalf("unexpected text when no bundle: %q", text)
			}
		})
	}
}

func TestReminderUnreadableIndexIsError(t *testing.T) {
	root := t.TempDir()
	if err := os.WriteFile(filepath.Join(root, "docs"), []byte("not a directory"), 0600); err != nil {
		t.Fatal(err)
	}
	_, _, err := Reminder(root)
	if err == nil {
		t.Fatal("expected an error")
	}
}

func TestReminderTextMatchesShell(t *testing.T) {
	raw, err := os.ReadFile(filepath.Join("..", "..", "scripts", "okf-reminder.sh"))
	if err != nil {
		t.Fatal(err)
	}
	var shellText string
	for line := range strings.SplitSeq(string(raw), "\n") {
		if value, ok := strings.CutPrefix(line, `echo "`); ok {
			shellText, _ = strings.CutSuffix(value, `"`)
			break
		}
	}
	if shellText == "" {
		t.Fatal("shell reminder text not found")
	}
	if ReminderText != shellText {
		t.Fatalf("ReminderText drifted\nwant: %q\ngot:  %q", shellText, ReminderText)
	}
}

func TestPathsFromExecutable(t *testing.T) {
	for _, tc := range []struct {
		name     string
		exe      string
		launcher string
	}{
		{"darwin arm64", filepath.Join("plugin", "bin", "darwin", "arm64", "okf"), filepath.Join("plugin", "scripts", "okf.cmd")},
		{"windows amd64", filepath.Join("plugin", "bin", "windows", "amd64", "okf.exe"), filepath.Join("plugin", "scripts", "okf.cmd")},
	} {
		t.Run(tc.name, func(t *testing.T) {
			binary, launcher := pathsFromExecutable(tc.exe)
			if binary != tc.exe {
				t.Fatalf("binary = %q, want %q", binary, tc.exe)
			}
			if launcher != tc.launcher {
				t.Fatalf("launcher = %q, want %q", launcher, tc.launcher)
			}
		})
	}
}
