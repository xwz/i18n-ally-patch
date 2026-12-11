package org.i18nally.jetbrainsideplugin.patch;

import com.intellij.codeInsight.daemon.DaemonCodeAnalyzer;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.startup.ProjectActivity;
import kotlin.Unit;
import kotlin.coroutines.Continuation;
import org.i18nally.jetbrainsideplugin.settings.AllyConfiguration;

/**
 * Local compatibility patch, not part of the original plugin.
 * The plugin loads .idea/i18nally.json only from ProjectManagerListener.projectOpened.
 * If that has not happened by the time startup activities run, load it here.
 */
public final class LoadConfigOnStartupActivity implements ProjectActivity {
  private static final Logger LOG = Logger.getInstance(LoadConfigOnStartupActivity.class);

  @Override
  public Object execute(Project project, Continuation<? super Unit> continuation) {
    ApplicationManager.getApplication().invokeLater(() -> {
      if (project.isDisposed()) return;
      try {
        AllyConfiguration ally = project.getService(AllyConfiguration.class);
        String loaded = ally.getConfigurationLoader().getLoadedFilename();
        LOG.info("i18n Ally patch: at startup loadedFilename=" + loaded + ", profiles=" + ally.getProfiles().size()
            + ", configFile=" + ally.getConfigurationLoader().getCurrentFilename());
        if (loaded == null) {
          ally.projectLoaded();
          LOG.info("i18n Ally patch: loaded config, loadedFilename=" + ally.getConfigurationLoader().getLoadedFilename()
              + ", profiles=" + ally.getProfiles().size());
          if (ally.getConfigurationLoader().getLoadedFilename() == null) {
            // The plugin swallows the failure into a notification; repeat the read to get the stack trace.
            try {
              ally.getConfigurationLoader().readExternalConfigWithMigration(new java.io.File(ally.getConfigurationLoader().getCurrentFilename()));
              LOG.info("i18n Ally patch: direct read succeeded, profiles=" + ally.getProfiles().size());
            } catch (Throwable t) {
              LOG.warn("i18n Ally patch: reading the config file failed", t);
            }
          }
          DaemonCodeAnalyzer.getInstance(project).restart();
        }
      } catch (Throwable t) {
        LOG.warn("i18n Ally patch: loading config at startup failed", t);
      }
    }, project.getDisposed());
    return Unit.INSTANCE;
  }
}
