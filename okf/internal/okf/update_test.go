package okf

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestNonBundleWritesNothing(t *testing.T) {
	setups := map[string]func(t *testing.T, root string){
		"no index": func(t *testing.T, root string) {
			writeTestFile(t, filepath.Join(root, "a.md"), []byte("---\ntitle: A\n---\n"))
		},
		"index without marker": func(t *testing.T, root string) {
			writeTestFile(t, filepath.Join(root, "a.md"), []byte("---\ntitle: A\n---\n"))
			writeTestFile(t, filepath.Join(root, "index.md"), []byte("# plain\n"))
		},
	}
	for setupName, setup := range setups {
		t.Run(setupName, func(t *testing.T) {
			root := t.TempDir()
			setup(t, root)
			if err := RegenerateIndex(root); err == nil || !strings.Contains(err.Error(), "okf:") {
				t.Fatalf("want okf error, got %v", err)
			}
			for _, name := range []string{"log.md", ".okf.lock"} {
				if _, err := os.Stat(filepath.Join(root, name)); !os.IsNotExist(err) {
					t.Fatalf("%s must not be created in a non-bundle dir (stat err: %v)", name, err)
				}
			}
		})
	}
}
