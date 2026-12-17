package gitlab

import (
	"log/slog"

	"gitlab.com/gitlab-org/api/client-go"
)

type ProjectCreator struct {
	gitlab          *gitlab.Client
	userName        string
	gitlabData      *Data
	retries         int
	userAccessLevel gitlab.AccessLevelValue
	log             *slog.Logger
}

func New(client *gitlab.Client, userName string, data *Data, retries int, accessLevel gitlab.AccessLevelValue, log *slog.Logger) *ProjectCreator {
	return &ProjectCreator{
		gitlab:          client,
		userName:        userName,
		gitlabData:      data,
		retries:         retries,
		userAccessLevel: accessLevel,
		log:             log,
	}
}
