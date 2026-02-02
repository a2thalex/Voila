#include "AudioPluginSearchThread.h"
#include "../uiCallback/UICallbackType.h"
#include "../uiCallback/UICallback.h"
#include "../AudioConfig.h"
#include "../Utils.h"

/** Plugin Searcher Path */
#if JUCE_WINDOWS
#define PluginSearcherPath "./PluginSearcher.exe"
#elif JUCE_LINUX
#define PluginSearcherPath "./PluginSearcher"
#elif JUCE_MAC
#define PluginSearcherPath "./PluginSearcher"
#else
#define PluginSearcherPath "./PluginSearcher"
#endif // JUCE_WINDOWS

AudioPluginSearchThread::AudioPluginSearchThread()
	: Thread("Audio Plugin Search Thread") {
	this->audioPluginManager = std::make_unique<juce::AudioPluginFormatManager>();
	this->audioPluginManager->addDefaultFormats();
}

AudioPluginSearchThread::~AudioPluginSearchThread() {
	if (this->isThreadRunning()) {
		this->stopThread(10000);  // 10 second timeout instead of infinite
	}
}

const juce::Array<juce::AudioPluginFormat*> AudioPluginSearchThread::getFormats() const {
	return this->audioPluginManager->getFormats();
}

std::tuple<bool, juce::KnownPluginList&> AudioPluginSearchThread::getPluginList() {
	if (this->isThreadRunning()) {
		return std::tuple<bool, juce::KnownPluginList&>(this->pluginListValidFlag, this->pluginList);
	}

	if (!this->pluginListValidFlag) {
		/** Read Temporary Sync */
		juce::String temporaryFilePath = AudioConfig::getPluginListTemporaryFilePath();
		juce::File temporaryFile =
			juce::File::getSpecialLocation(
				juce::File::SpecialLocationType::hostApplicationPath).getParentDirectory().getChildFile(temporaryFilePath);
		if (temporaryFile.existsAsFile()) {
			/** Load From Xml File */
			if (auto xmlElement = juce::XmlDocument::parse(temporaryFile)) {
				/** Create Plugin List From Xml Data */
				this->pluginList.recreateFromXml(*xmlElement);

				/** Set List Valid Flag And Return */
				this->pluginListValidFlag = true;
				return std::tuple<bool, juce::KnownPluginList&>(true, this->pluginList);
			}
		}

		return std::tuple<bool, juce::KnownPluginList&>(false, this->pluginList);
	}

	return std::tuple<bool, juce::KnownPluginList&>(true, this->pluginList);
}

void AudioPluginSearchThread::searchNow() {
	if (this->isThreadRunning()) { return; }

	this->startThread();
}

void AudioPluginSearchThread::clearList() {
	if (this->isThreadRunning()) {
		this->stopThread(10000);  // 10 second timeout instead of infinite
	}

	UICallbackAPI<bool>::invoke(UICallbackType::PluginSearchStateChanged, true);

	this->pluginList.clear();
	this->pluginList.clearBlacklistedFiles();
	this->pluginListValidFlag = false;

	UICallbackAPI<bool>::invoke(UICallbackType::PluginSearchStateChanged, false);
}

void AudioPluginSearchThread::clearTemporary() {
	if (this->isThreadRunning()) {
		this->stopThread(10000);  // 10 second timeout instead of infinite
	}

	UICallbackAPI<bool>::invoke(UICallbackType::PluginSearchStateChanged, true);

	this->pluginList.clear();
	this->pluginList.clearBlacklistedFiles();
	this->clearTemporaryInternal();
	this->pluginListValidFlag = false;

	UICallbackAPI<bool>::invoke(UICallbackType::PluginSearchStateChanged, false);
}

const juce::StringArray AudioPluginSearchThread::getBlackList() const {
	juce::File file = this->getBlackListFileInternal();

	juce::StringArray result;
	if (file.existsAsFile()) {
		file.readLines(result);
	}
	result.removeEmptyStrings(true);

	return result;
}

void AudioPluginSearchThread::addToBlackList(const juce::String& plugin) const {
	auto list = this->getBlackList();

	if (!list.contains(plugin)) {
		list.add(plugin);
	}

	this->saveBlackListInternal(list);
}

void AudioPluginSearchThread::removeFromBlackList(const juce::String& plugin) const {
	auto list = this->getBlackList();

	list.removeString(plugin);

	this->saveBlackListInternal(list);
}

const juce::StringArray AudioPluginSearchThread::getSearchPath() const {
	juce::File file = this->getSearchPathFileInternal();

	juce::StringArray result;
	if (file.existsAsFile()) {
		file.readLines(result);
	}
	result.removeEmptyStrings(true);

	return result;
}

void AudioPluginSearchThread::addToSearchPath(const juce::String& path) const {
	auto paths = this->getSearchPath();

	if (!paths.contains(path)) {
		paths.add(path);
	}

	this->saveSearchPathInternal(paths);
}

void AudioPluginSearchThread::removeFromSearchPath(const juce::String& path) const {
	auto paths = this->getSearchPath();

	paths.removeString(path);

	this->saveSearchPathInternal(paths);
}

void AudioPluginSearchThread::run() {
	/** Search Start */
	juce::MessageManager::callAsync(
		[] { UICallbackAPI<bool>::invoke(UICallbackType::PluginSearchStateChanged, true); });

	/** Get Temporary File */
	juce::String temporaryFilePath = AudioConfig::getPluginListTemporaryFilePath();
	juce::File temporaryFile =
		juce::File::getSpecialLocation(
			juce::File::SpecialLocationType::hostApplicationPath).getParentDirectory().getChildFile(temporaryFilePath);

	/** If Temporary File Doesn't Exist */
	if (!temporaryFile.existsAsFile()) {
		/** Init Child Process */
		juce::ChildProcess process;

		/** Get Searcher Path */
		juce::File searcher = juce::File::getSpecialLocation(juce::File::hostApplicationPath)
			.getParentDirectory().getChildFile(PluginSearcherPath);
		juce::String searcherPath = searcher.getFullPathName().quoted();

		/** Get Command Args */
		juce::String arg0 = AudioConfig::getPluginSearchPathListFilePath().quoted();
		juce::String arg1 = AudioConfig::getPluginListTemporaryFilePath().quoted();
		juce::String arg2 = AudioConfig::getPluginBlackListFilePath().quoted();
		juce::String arg3 = AudioConfig::getDeadPluginListPath().quoted();

		/** Get Process Command */
		juce::String processCommand
			= searcherPath + " " + arg0 + " " + arg1 + " " + arg2 + " " + arg3;

		/** Start Process */
		process.start(processCommand);

		/** Wait For Process Finished */
		juce::String fullOutTemp;
		char outTemp[1000] = { 0 };
		while (process.isRunning()) {
			/** Check If Thread Terminate */
			if (this->threadShouldExit()) {
				process.kill();

				/** Search End */
				juce::MessageManager::callAsync(
					[] { UICallbackAPI<bool>::invoke(UICallbackType::PluginSearchStateChanged, false); });
				return;
			}

			/** Get Output */
			int outputSize = process.readProcessOutput(outTemp, 1000);
			while (outputSize > 0) {
				juce::String mesTemp = juce::String::createStringFromData(outTemp, outputSize).replaceCharacter('\x01b', ' ');
				fullOutTemp += mesTemp;

				/** Send */
				juce::MessageManager::callAsync(
					[mesTemp] { UICallbackAPI<const juce::String&>::invoke(
						UICallbackType::PluginSearchMessage, mesTemp); });

				outputSize = process.readProcessOutput(outTemp, 1000);
			}

			/** Thread Sleep */
			juce::Thread::sleep(100);
		}

		/** Get Exit Code */
		int exitCode = process.getExitCode();
		if (exitCode != 0) {
			/** Get Output */
			int outputSize = process.readProcessOutput(outTemp, 1000);
			while (outputSize > 0) {
				juce::String mesTemp = juce::String::createStringFromData(outTemp, outputSize).replaceCharacter('\x01b', ' ');
				fullOutTemp += mesTemp;

				outputSize = process.readProcessOutput(outTemp, 1000);
			}

			/** Write Failed Log */
			juce::String logDirPath = AudioConfig::getLogDirPath();
			juce::File logDir =
				juce::File::getSpecialLocation(
					juce::File::SpecialLocationType::hostApplicationPath).getParentDirectory().getChildFile(logDirPath);
			logDir.createDirectory();

			juce::File logFile = logDir.getChildFile("PluginScan_" + juce::Time::getCurrentTime().toISO8601(false) + ".log");
			juce::FileOutputStream logOut(logFile);
			logOut.setPosition(0);
			logOut.truncate();
			logOut.writeText(fullOutTemp, false, false,
#if JUCE_WINDOWS
				"\r\n"
#else
				"\n"
#endif
			);
			logOut.flush();

			/** Send Failed Message */
			juce::String mes = "Plugin Scan Process has failed with exit code: " + juce::String{ exitCode } + "\n"
				+ "The program output log used to assist in troubleshooting has been written to: \n"
				+ logFile.getFullPathName();
			juce::MessageManager::callAsync(
				[mes] { UICallbackAPI<const juce::String&, const juce::String&>::invoke(
					UICallbackType::ErrorAlert, "Plugin Scaning", mes); });
		}
	}

	/** Read Temporary File */
	if (temporaryFile.existsAsFile()) {
		/** Load From Xml File */
		if (auto xmlElement = juce::XmlDocument::parse(temporaryFile)) {
			/** Create Plugin List From Xml Data */
			this->pluginList.recreateFromXml(*xmlElement);

			/** Set List Valid Flag */
			this->pluginListValidFlag = true;

			/** Search End */
			juce::MessageManager::callAsync(
				[] { UICallbackAPI<bool>::invoke(UICallbackType::PluginSearchStateChanged, false); });
			return;
		}
		else {
			/** The Xml File Is Invalid, Remove It */
			temporaryFile.deleteFile();
		}
	}

	/** Search End */
	juce::MessageManager::callAsync(
		[] { UICallbackAPI<bool>::invoke(UICallbackType::PluginSearchStateChanged, false); });
}

void AudioPluginSearchThread::clearTemporaryInternal() const {
	juce::String temporaryFilePath = AudioConfig::getPluginListTemporaryFilePath();
	juce::File temporaryFile =
		juce::File::getSpecialLocation(
			juce::File::SpecialLocationType::hostApplicationPath).getParentDirectory().getChildFile(temporaryFilePath);
	if (temporaryFile.existsAsFile()) {
		/** Remove Temporary File */
		temporaryFile.deleteFile();
	}
}

const juce::File AudioPluginSearchThread::getBlackListFileInternal() const {
	juce::String blackListFilePath = AudioConfig::getPluginBlackListFilePath();
	return juce::File::getSpecialLocation(
		juce::File::SpecialLocationType::hostApplicationPath).getParentDirectory().getChildFile(blackListFilePath);
}

void AudioPluginSearchThread::saveBlackListInternal(const juce::StringArray& blackList) const {
	juce::File file = this->getBlackListFileInternal();
	if (!file.getParentDirectory().exists()) {
		file.getParentDirectory().createDirectory();
	}
	file.replaceWithText(blackList.joinIntoString("\n"));
}

const juce::File AudioPluginSearchThread::getSearchPathFileInternal() const {
	juce::String pathListFilePath = AudioConfig::getPluginSearchPathListFilePath();
	return juce::File::getSpecialLocation(
		juce::File::SpecialLocationType::hostApplicationPath).getParentDirectory().getChildFile(pathListFilePath);
}

void AudioPluginSearchThread::saveSearchPathInternal(const juce::StringArray& paths) const {
	juce::File file = this->getSearchPathFileInternal();
	if (!file.getParentDirectory().exists()) {
		file.getParentDirectory().createDirectory();
	}
	file.replaceWithText(paths.joinIntoString("\n"));
}
