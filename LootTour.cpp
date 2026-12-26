#include "SurvivalCharacter.h"
#include "SurvivalSceneryActor.h"
#include "Components/CapsuleComponent.h"
#include "SurvivalBrood.h"
#include "SurvivalEcology.h"
#include "SurvivalValleyModel.h"
#include "SurvivalInventoryComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

// Compiled only in the isolated QA checkout. The four takes share one satchel.
void ASurvivalCharacter::BiomeTour(float Dt){
    auto* PC=Cast<APlayerController>(Controller);
    if(!PC || !Valley.IsValid() || !bStyleStarted || !Inventory || !Vitals)return;
    if(bStartingStyle){EnterWorld();return;}
    const FString Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Biomes"));
    const int TickNo=TourTick++;
    if(TickNo==25){
        IFileManager::Get().MakeDirectory(*Folder,true);
        EnableSandbox();OpenArmory();EquipWeapon();
        Wildlife=MakeShared<DzEco::World>();
        Wildlife->seedHunts();
        WildActors.SetNum(DzEco::Population+DzEco::Slots);
    }
    if(TickNo<60)return;
    constexpr int Frames=400, Warm=24;
    const int Take=(TickNo-60)/(Frames+Warm);
    const int F=(TickNo-60)%(Frames+Warm)-Warm;
    if(Take>=4){
        if(F==0){UE_LOG(LogTemp,Display,TEXT("LootFilm complete"));FPlatformMisc::RequestExit(false);}
        return;
    }
    constexpr int Places[]={4,0,1,2};
    constexpr int Beds[]={0,3,6,1};
    const int K=Places[Take],N=Beds[Take];
    const auto Bed=DzLoot::Spot(K,N);
    const auto Centre=DzHabitat::Centre(K);
    const auto Base=Valley->ValleyOrigin;
    const FVector Crop=Base+FVector(Bed.x,Bed.y,DzValley::SurfaceZ(Bed.x,Bed.y));
    const auto Dir=FVector(Centre.x-Bed.x,Centre.y-Bed.y,0).GetSafeNormal2D();
    const int Id=Wildlife->patrols[K][4]*DzEco::Slots;
    if(F==-Warm){
        LeaveWild(false);DuelTarget.Reset();Attack={};BattleLive=false;
        GetCharacterMovement()->StopMovementImmediately();
        const auto Start=Crop-Base-Dir*595.;
        SetActorLocation(Base+FVector(Start.X,Start.Y,DzValley::SurfaceZ(Start.X,Start.Y)+99.),false,nullptr,ETeleportType::TeleportPhysics);
        PC->SetControlRotation(FRotator(-14,Dir.Rotation().Yaw,0));
        Vitals->Vitals.Health=100.f;Vitals->Vitals.Stamina=100.f;
        EquipWeapon();
    }
    Atlas=F>=321;
    if(Atlas)MapChoice.Focus=DzFieldUI::MapSelection::Sector(Centre.x,Centre.y);
    if(F<106){
        const double Gap=FVector::Dist2D(Crop,GetActorLocation());
        PC->SetControlRotation((Crop+FVector(0,0,53)-GetPawnViewLocation()).Rotation());
        if(F>=6 && F<57 && Gap>166.)MoveForward(Gap>290.?.78f:.34f);
        if(F==60 || (F==69 && !LocalGoods.stock[K][N%2])){
            GatherLocal();
            UE_LOG(LogTemp,Display,TEXT("LootFilm take=%d frame=%d gap=%d gathered=%d bonus=%d"),Take,F,int(Gap),LocalGoods.stock[K][N%2],LocalGoods.stock[K][2]);
        }
    }
    if(F==106){
        const auto Ahead=GetActorLocation()-Base+Dir*575.;
        auto& Beast=Wildlife->animals[Id];
        Beast.pos={float(Ahead.X),float(Ahead.Y)};
        auto* Mob=CreateWildActor(Id);
        if(Mob){
            Mob->SetActorRotation((-Dir).Rotation());
            if(WildGroup.join(*Wildlife,Id)){
                WildDuel=Id;DuelTarget=Mob;DuelFeedback={};Attack={};Guarding=false;
                Mob->GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
                Mob->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
                BattleLive=true;
                UE_LOG(LogTemp,Display,TEXT("LootFilm take=%d species=%d level=%d hp=%d weapon=%d"),Take,Mob->Brain.Id,Mob->Brain.Level,int(Mob->Brain.Health),int(CombatWeapon()));
            }
        }
    }
    BattleFrames=Take*Frames+F;
    if(F>=106 && F<321 && DuelTarget.IsValid()){
        const auto Delta=DuelTarget->GetActorLocation()-GetActorLocation();
        const auto Face=(DuelTarget->GetActorLocation()+FVector(0,0,28)-GetPawnViewLocation()).Rotation();
        PC->SetControlRotation(FRotator(FMath::Clamp(Face.Pitch,-37.,16.),Face.Yaw,0));
        if(Delta.Size2D()>148.)MoveForward(.74f);
        if(Delta.Size2D()<181. && Attack.Mode==DzCombat::Phase::Idle)TryCombat();
    }
    if(F==320){
        const auto& Items=LocalGoods.stock[K];
        UE_LOG(LogTemp,Display,TEXT("LootFilm take=%d alive=%d stock=%d,%d,%d,%d,%d,%d"),Take,int(DuelTarget.IsValid()),Items[0],Items[1],Items[2],Items[3],Items[4],Items[5]);
    }
    if(F>=0){
        const FString File=Folder/FString::Printf(TEXT("grove%04d.png"),Take*Frames+F);
        FScreenshotRequest::RequestScreenshot(File,false,false);
    }
}
