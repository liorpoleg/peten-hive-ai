package mock

import "gitlab-service/hive"

type InMemoryHiveClient struct{}

func (h *InMemoryHiveClient) Token() string {
	return ""
}

func (h *InMemoryHiveClient) SetToken(_ string) {
}

func New() hive.Client {
	return &InMemoryHiveClient{}
}

func (*InMemoryHiveClient) UpdateAssignmentDescription(_ int, _ string) {}
