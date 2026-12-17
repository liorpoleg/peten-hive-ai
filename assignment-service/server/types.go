package server

import (
	gitlabWrapper "gitlab-service/gitlab"
)

type NewFormat struct {
	Gitlab      *gitlabWrapper.Data `json:"gitlab"`
	Description *Description        `json:"description"`
}
type OldFormat struct {
	Gitlab struct {
		ProjectName    string `json:"projectName"`
		DstNamespace   string `json:"dstNamespace"`
		SrcRepository  string `json:"srcRepository"`
		BaseBranchName string `json:"baseBranchName"`
		WorkBranchName string `json:"workBranchName"`
		BrowseOnly     *bool  `json:"browseOnly"`
	} `json:"gitlab"`
}

type Request struct {
	UserName       string                 `json:"user_name"`
	AssignmentID   int                    `json:"assignment_id"`
	ExerciseID     int                    `json:"exercise_id"`
	OnCreationData map[string]interface{} `json:"data"`
}

type Description struct {
	Instructions      []string `json:"instructions"`
	CustomInstruction *string  `json:"custom_instructions"`
}
