package server_test

import (
	"gitlab-service/server"
	"path/filepath"
	"runtime"
	"testing"

	"gitlab.com/gitlab-org/api/client-go"
)

func TestRunTemplate(t *testing.T) {
	a := struct {
		UserName       string
		WorkBranchName string
		Project        *gitlab.Project
	}{
		UserName:       "student-0",
		WorkBranchName: "work_branch_name",
		Project: &gitlab.Project{
			ID:                0,
			HTTPURLToRepo:     "https://bislab/students/python/student-0/aaa_bbb",
			WebURL:            "",
			Name:              "aaa_bbb",
			NameWithNamespace: "",
			Path:              "",
			PathWithNamespace: "",
		},
	}
	_, filename, _, ok := runtime.Caller(0)
	if !ok {
		t.Fatal("failed to resolve test source path")
	}
	templatePath := filepath.Join(filepath.Dir(filename), "..", "templates", "git.md")
	got, err := server.RunTemplate(templatePath, a)
	if err != nil {
		t.Error(err)
		return
	}

	t.Log(got)
}
