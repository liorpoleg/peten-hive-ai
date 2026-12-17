package server

import (
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"path/filepath"
	"regexp"

	gitlabWrapper "gitlab-service/gitlab"

	"github.com/gofiber/fiber/v2"
	"gitlab.com/gitlab-org/api/client-go"
)

const RepoCreationFailed = "# ❌ Failed to create a Gitlab repository"
const gitTemplate = "git.md"
const shortGitTemplate = "short-git.md"

func (s *Server) OnNewAssignment(ctx *fiber.Ctx) error {
	var body Request
	if err := ctx.BodyParser(&body); err != nil {
		return fmt.Errorf("failed to parse the request body: %w", err)
	}

	log := s.requestLogger(ctx, body)

	s.auth(ctx)

	onCreationData, err := convertFormats(body.OnCreationData)
	if err != nil {
		return fmt.Errorf("failed to parse the request body: %w", err)
	}

	if s.config.BisNumber != 0 {
		m1 := regexp.MustCompile(`bis[0-9]+`)
		onCreationData.Gitlab.Namespace = m1.ReplaceAllString(onCreationData.Gitlab.Namespace, fmt.Sprintf("bis%d", s.config.BisNumber))
	}

	gitlabData := onCreationData.Gitlab

	if gitlabData != nil {
		go s.hive.UpdateAssignmentDescription(body.AssignmentID, "Your repo is getting ready please wait....")
		project, err := s.processGitlab(gitlabData, body.UserName, log)
		if err != nil {
			res2, _ := json.Marshal(body)
			log.Error(err.Error(), "body", res2)

			go s.hive.UpdateAssignmentDescription(body.AssignmentID, fmt.Sprintf("%s\nrequestID=%s", RepoCreationFailed, requestID(ctx)))
			return err
		}
		log.Info("creating description")

		templateFile := gitTemplate
		detailedInstructions := gitlabData.DetailedInstructions
		if detailedInstructions != nil && !*detailedInstructions {
			templateFile = shortGitTemplate
		}

		templateData := struct {
			UserName       string
			BaseBranchName string
			WorkBranchName string
			Project        *gitlab.Project
		}{body.UserName, gitlabData.BaseBranchName, gitlabData.WorkBranchName, project}

		path := filepath.Join(s.config.TemplatesPath, templateFile)
		if err := s.UpdateAssignmentWithTemplate(body.AssignmentID, path, templateData); err != nil {
			log.Error(err.Error())
		}

		return nil
	}

	if onCreationData.Description != nil {
		desc := onCreationData.Description

		for _, t := range desc.Instructions {
			if err := s.UpdateAssignmentWithTemplate(body.AssignmentID, filepath.Join(s.config.TemplatesPath, t), body); err != nil {
				log.Error(err.Error())
			}
		}
	}

	return ctx.SendString("DONE")
}

func convertFormats(data map[string]interface{}) (*NewFormat, error) {
	newFormat := &NewFormat{}

	marshal, _ := json.Marshal(data)

	if err := json.Unmarshal(marshal, newFormat); err != nil {
		return nil, err
	}

	if newFormat.Gitlab.Namespace == "" {
		oldFormat := &OldFormat{}
		if err := json.Unmarshal(marshal, oldFormat); err != nil {
			return nil, err
		}

		newFormat.Gitlab.Namespace = oldFormat.Gitlab.DstNamespace
		newFormat.Gitlab.NewRepoName = oldFormat.Gitlab.ProjectName
		newFormat.Gitlab.BaseBranchName = oldFormat.Gitlab.BaseBranchName
		newFormat.Gitlab.WorkBranchName = oldFormat.Gitlab.WorkBranchName
		newFormat.Gitlab.SourceRepo = oldFormat.Gitlab.SrcRepository

		newFormat.Gitlab.DetailedInstructions = oldFormat.Gitlab.BrowseOnly
	}

	return newFormat, nil
}

func (s *Server) processGitlab(data *gitlabWrapper.Data, username string, log *slog.Logger) (*gitlab.Project, error) {
	wrapper := gitlabWrapper.New(s.gitlab,
		username, data, s.config.Retries, s.config.AccessLevel, log)

	user, exists := wrapper.GetUser()
	if !exists {
		return nil, fiber.NewError(fiber.StatusBadRequest, "user doesn't exist on gitlab")
	}

	// create namespace
	_, exists = wrapper.GetNamespace()
	if !exists {
		log.Info("creating namespace for the subject")
		var err error
		_, err = wrapper.CreateNamespace()
		if err != nil {
			var e *gitlab.ErrorResponse
			if errors.As(err, &e) {
				log.Error(e.Message)
			}

			return nil, fiber.NewError(fiber.StatusInternalServerError, "failed to create namespace")
		}
	}

	log.Info("checking if the users subgroup exists")
	usersGroup, exists := wrapper.GetUsersGroup()
	if !exists {
		log.Info("creating subgroup for the user")
		var err error
		usersGroup, err = wrapper.CreateUsersSubGroup()
		if err != nil {
			var e *gitlab.ErrorResponse
			if errors.As(err, &e) {
				log.Error(e.Message)
			}

			return nil, fiber.NewError(fiber.StatusInternalServerError, "failed to create subgroup")
		}
	}

	log.Info("check if target repo exists")
	project, exists := wrapper.GetProject()
	if exists {
		log.Info("project already exists")
		return project, nil
	}

	project, err := wrapper.CreateRepoInGroup(usersGroup)
	if err != nil {
		return nil, fmt.Errorf("failed to create new repo inside the users group: %w", err)
	}

	log.Info("created repo", slog.String("path", project.Path))

	if err = wrapper.AddUserToProject(user, project); err != nil {
		return nil, fmt.Errorf("failed to add user to project: %w", err)
	}

	if data.WorkBranchName == data.BaseBranchName {
		if err = wrapper.RemoveBranchProtection(project); err != nil {
			log.Error("failed to remove branch protection:", "error", err.Error())
		}
	}

	return project, nil
}
