### Browse on Gitlab: [link]({{.Project.HTTPURLToRepo}})

```shell
# clone using HTTP
git clone {{.Project.HTTPURLToRepo}}

# or clone using SSH 
git clone {{.Project.SSHURLToRepo}}

```

```shell
cd {{.Project.Name}}
git switch {{.WorkBranchName}}

# Start working...
git status

git add .

# Commit your changes...
git commit -m "Initial Commit"
# Push your work...
git push origin {{.WorkBranchName}}
```

Respond to this page once you're done.
