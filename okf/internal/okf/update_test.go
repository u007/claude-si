package okf

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestNonBundleWritesNothing(t *testing.T) {
	cases := map[string]func(root string) error{
		"RegenerateIndex": RegenerateIndex,
	}
	setups := map[string]func(t *testing.T, root string){
		"no index": func(t *testing.T, root string) {
			writeTestFile(t, filepath.Join(root, "a.md"), []byte("---\ntitle: A\n---\n"))
		},
		"index without marker": func(t *testing.T, root string) {
			writeTestFile(t, filepath.Join(root, "a.md"), []byte("---\ntitle: A\n---\n"))
			writeTestFile(t, filepath.Join(root, "index.md"), []byte("# plain\n"))
		},
	}
	for opName, op := range cases {
		for setupName, setup := range setups {
			t.Run(opName+"/"+setupName, func(t *testing.T) {
				root := t.TempDir()
				setup(t, root)
				if err := op(root); err == nil || !strings.Contains(err.Error(), "okf:") {
					t.Fatalf("want okf error, got %v", err)
				}
				if _, err := os.Stat(filepath.Join(root, ".okf.lock")); !os.IsNotExist(err) {
					t.Fatalf(".okf.lock must not be created in a non-bundle dir (stat err: %v)", err)
				}
			})
		}
	}
}
